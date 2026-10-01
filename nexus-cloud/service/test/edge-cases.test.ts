import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { createServer, type Server } from 'node:net';
import type { AddressInfo } from 'node:net';
import { Readable } from 'node:stream';
import { randomBytes, randomUUID } from 'node:crypto';
import { eq } from 'drizzle-orm';
import { AbortMultipartUploadCommand } from '@aws-sdk/client-s3';
import { PART_SIZE, s3Client, startTestApp, uploadFile, type TestApp } from './app.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { uploads } from '../src/database/schema.js';
import { ClamAvScanner } from '../src/scanning/clamav.js';
import { PlansService } from '../src/plans/plans.service.js';
import { loadConfig, ConfigError, type AppConfig } from '../src/config/config.js';
import { parseRange } from '../src/files/versions.service.js';

/** Serwer TCP udający clamd z zadaną odpowiedzią — przypadki, których prawdziwy ClamAV nie wywoła na żądanie. */
async function fakeClamd(reply: string | null): Promise<{ port: number; server: Server }> {
  const server = createServer((socket) => {
    socket.on('data', () => undefined);
    if (reply === null) {
      socket.destroy();
      return;
    }
    socket.on('data', (chunk: Buffer) => {
      // Porcja zerowa kończy strumień INSTREAM.
      if (chunk.subarray(-4).equals(Buffer.alloc(4))) socket.end(`${reply}\0`);
    });
  });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  return { port: (server.address() as AddressInfo).port, server };
}

const scannerFor = (port: number) =>
  new ClamAvScanner({ CLAMAV_HOST: '127.0.0.1', CLAMAV_PORT: port } as AppConfig);

describe('ClamAV — odpowiedzi nietypowe', () => {
  it('nieznana odpowiedź i zerwane połączenie kończą się błędem', async () => {
    const weird = await fakeClamd('stream: ERROR size limit');
    await expect(scannerFor(weird.port).scan(Readable.from([Buffer.from('abc')]))).rejects.toThrow(
      /Nieoczekiwana/,
    );
    weird.server.close();
    const dropped = await fakeClamd(null);
    await expect(
      scannerFor(dropped.port).scan(Readable.from([Buffer.from('abc')])),
    ).rejects.toThrow();
    dropped.server.close();
  });

  it('błąd strumienia źródłowego przerywa skan', async () => {
    const ok = await fakeClamd('stream: OK');
    const failing = new Readable({
      read() {
        this.destroy(new Error('źródło padło'));
      },
    });
    await expect(scannerFor(ok.port).scan(failing)).rejects.toThrow('źródło padło');
    ok.server.close();
  });

  it('duży strumień dzielony na porcje 64 KiB', async () => {
    const ok = await fakeClamd('stream: OK');
    await expect(
      scannerFor(ok.port).scan(Readable.from([Buffer.alloc(200 * 1024, 1)])),
    ).resolves.toEqual({ status: 'clean' });
    ok.server.close();
  });
});

describe('upload przy niedostępnym skanerze (fail-closed)', () => {
  let test: TestApp;
  beforeAll(async () => {
    const closed = await fakeClamd(null);
    test = await startTestApp({ CLAMAV_HOST: '127.0.0.1', CLAMAV_PORT: String(closed.port) });
  });
  afterAll(() => test.close());

  it('zwraca 503 i nie tworzy pliku', async () => {
    const token = await test.account.token(randomUUID());
    const response = await uploadFile(test, token, Buffer.from('treść'), { name: 'bez-skanu.txt' });
    expect(response.statusCode).toBe(503);
    expect(response.json()).toMatchObject({ code: 'scan_unavailable' });
    expect((await test.request('GET', '/v1/nodes', { token })).json()).toEqual({ items: [] });
    // Plik większy niż bufor strumienia: odczyt z magazynu nie może się zawiesić bez skanera.
    const large = await uploadFile(test, token, randomBytes(PART_SIZE), { name: 'duży.bin' });
    expect(large.json()).toMatchObject({ code: 'scan_unavailable' });
  });

  it('błąd magazynu przy składaniu uploadu kończy upload jako przerwany', async () => {
    const token = await test.account.token(randomUUID());
    const created = (
      await test.request('POST', '/v1/uploads', { token, body: { name: 'x.bin', size: 3 } })
    ).json<{ id: string }>();
    await test.request('PUT', `/v1/uploads/${created.id}/parts/1`, {
      token,
      raw: Buffer.from('abc'),
    });
    const db = test.app.get<Database>(DATABASE);
    const [row] = await db.select().from(uploads).where(eq(uploads.id, created.id));
    const s3 = s3Client();
    await s3.send(
      new AbortMultipartUploadCommand({
        Bucket: test.config.S3_BUCKET,
        Key: row?.objectKey,
        UploadId: row?.s3UploadId,
      }),
    );
    s3.destroy();
    const failed = await test.request('POST', `/v1/uploads/${created.id}/complete`, { token });
    expect(failed.statusCode).toBe(500);
    const [after] = await db.select().from(uploads).where(eq(uploads.id, created.id));
    expect(after?.status).toBe('aborted');
  });

  it('limity planów: pamięć podręczna przy awarii Account, 503 bez żadnych danych', async () => {
    const plans = test.app.get(PlansService);
    await expect(plans.limits('free')).resolves.toMatchObject({
      cloudStorageBytes: 10 * 1024 * 1024,
    });
    test.account.plansStatus = 500;
    (plans as unknown as { cache: { fetchedAt: number } }).cache.fetchedAt = 0;
    await expect(plans.limits('plus')).resolves.toMatchObject({ fileVersionsRetentionDays: 180 });

    const fresh = new PlansService(test.config);
    await expect(fresh.limits('free')).rejects.toMatchObject({ code: 'plans_unavailable' });
    test.account.plansStatus = 200;

    const empty = new PlansService({ ...test.config, ACCOUNT_INTERNAL_URL: 'http://127.0.0.1:1' });
    await expect(empty.limits('free')).rejects.toMatchObject({ code: 'plans_unavailable' });
  });
});

describe('funkcje pomocnicze', () => {
  it('parseRange', () => {
    expect(parseRange(undefined, 10)).toBeUndefined();
    expect(parseRange('bytes=0-99', 10)).toEqual({ start: 0, end: 9 });
    expect(parseRange('bytes=-100', 10)).toEqual({ start: 0, end: 9 });
    expect(() => parseRange('bytes=0-1,3-4', 10)).toThrow();
  });

  it('konfiguracja: błędy walidacji', () => {
    expect(() => loadConfig({})).toThrow(ConfigError);
  });
});
