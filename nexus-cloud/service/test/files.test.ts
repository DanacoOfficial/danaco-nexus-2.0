import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { createHash, randomBytes, randomUUID } from 'node:crypto';
import { HeadObjectCommand } from '@aws-sdk/client-s3';
import { buildOpenApiDocument } from '../src/openapi-document.js';
import { EICAR, PART_SIZE, s3Client, startTestApp, uploadFile, type TestApp } from './app.js';

let test: TestApp;
let user: string;
let token: string;

beforeAll(async () => {
  test = await startTestApp();
  user = randomUUID();
  token = await test.account.token(user, { plan: 'plus' });
});
afterAll(() => test.close());

const sha = (content: Buffer) => createHash('sha256').update(content).digest('hex');

describe('uwierzytelnianie', () => {
  it('odrzuca brak tokenu, zły podpis, zły zakres i token usługowy', async () => {
    expect((await test.request('GET', '/v1/nodes')).statusCode).toBe(401);
    expect((await test.request('GET', '/v1/nodes', { token: 'x.y.z' })).statusCode).toBe(401);
    const noScope = await test.account.token(user, { scope: 'account' });
    const forbidden = await test.request('GET', '/v1/nodes', { token: noScope });
    expect(forbidden.statusCode).toBe(403);
    expect(forbidden.json()).toMatchObject({ code: 'insufficient_scope' });
    const internal = await test.account.token(user, { audience: 'nexus-internal', scope: 'cloud' });
    expect((await test.request('GET', '/v1/nodes', { token: internal })).statusCode).toBe(401);
    const idToken = await test.account.token(user, { typ: 'JWT' });
    expect((await test.request('GET', '/v1/nodes', { token: idToken })).statusCode).toBe(401);
  });

  it('token bez zakresu jest odrzucany, bez planu oznacza plan darmowy', async () => {
    expect(
      (
        await test.request('GET', '/v1/nodes', {
          token: await test.account.token(user, { scope: null }),
        })
      ).statusCode,
    ).toBe(403);
    const noPlan = await test.account.token(randomUUID(), { plan: null });
    expect((await test.request('GET', '/v1/usage', { token: noPlan })).json()).toMatchObject({
      limitBytes: 10 * 1024 * 1024,
    });
  });

  it('kontrakt OpenAPI 3.1 obejmuje trasy publiczne, bez API wewnętrznego', () => {
    const document = buildOpenApiDocument(test.app);
    expect(document.openapi).toBe('3.1.0');
    expect(Object.keys(document.paths)).toEqual(
      expect.arrayContaining([
        '/v1/nodes',
        '/v1/uploads/{id}/parts/{partNumber}',
        '/v1/public/shares/{token}',
        '/v1/backups',
      ]),
    );
    expect(Object.keys(document.paths).some((path) => path.startsWith('/internal'))).toBe(false);
  });

  it('health: live i ready (baza + magazyn)', async () => {
    const traced = await test.request('GET', '/health/live', {
      headers: { 'x-request-id': 'zadanie-12345678' },
    });
    expect(traced.statusCode).toBe(200);
    expect((await test.request('GET', '/health/live')).json()).toEqual({ status: 'ok' });
    expect((await test.request('GET', '/health/ready')).json()).toEqual({ status: 'ok' });
  });
});

describe('foldery', () => {
  it('tworzy, listuje, zmienia nazwę, przenosi i pilnuje unikalności nazw', async () => {
    const docs = (
      await test.request('POST', '/v1/folders', { token, body: { name: 'Dokumenty' } })
    ).json<{ id: string }>();
    const photos = (
      await test.request('POST', '/v1/folders', { token, body: { name: 'Zdjęcia' } })
    ).json<{ id: string }>();
    const inner = (
      await test.request('POST', '/v1/folders', {
        token,
        body: { name: 'Faktury', parentId: docs.id },
      })
    ).json<{ id: string; parentId: string }>();
    expect(inner.parentId).toBe(docs.id);

    const duplicate = await test.request('POST', '/v1/folders', {
      token,
      body: { name: 'Dokumenty' },
    });
    expect(duplicate.statusCode).toBe(409);
    expect(duplicate.json()).toMatchObject({ code: 'name_taken' });

    const root = (await test.request('GET', '/v1/nodes', { token })).json<{
      items: { name: string }[];
    }>();
    expect(root.items.map((item) => item.name)).toEqual(
      expect.arrayContaining(['Dokumenty', 'Zdjęcia']),
    );
    const children = (await test.request('GET', `/v1/nodes?parentId=${docs.id}`, { token })).json<{
      items: unknown[];
    }>();
    expect(children.items).toHaveLength(1);

    const renamed = await test.request('PATCH', `/v1/nodes/${inner.id}`, {
      token,
      body: { name: '  Rachunki ' },
    });
    expect(renamed.json()).toMatchObject({ name: 'Rachunki' });
    const moved = await test.request('PATCH', `/v1/nodes/${inner.id}`, {
      token,
      body: { parentId: photos.id },
    });
    expect(moved.json()).toMatchObject({ parentId: photos.id });
    const toRoot = await test.request('PATCH', `/v1/nodes/${inner.id}`, {
      token,
      body: { parentId: null },
    });
    expect(toRoot.json()).toMatchObject({ parentId: null });
    await test.request('PATCH', `/v1/nodes/${inner.id}`, { token, body: { parentId: photos.id } });

    const cycle = await test.request('PATCH', `/v1/nodes/${photos.id}`, {
      token,
      body: { parentId: inner.id },
    });
    expect(cycle.json()).toMatchObject({ code: 'invalid_move' });
    const self = await test.request('PATCH', `/v1/nodes/${photos.id}`, {
      token,
      body: { parentId: photos.id },
    });
    expect(self.statusCode).toBe(409);
    const clash = await test.request('PATCH', `/v1/nodes/${photos.id}`, {
      token,
      body: { name: 'Dokumenty' },
    });
    expect(clash.json()).toMatchObject({ code: 'name_taken' });
    expect(
      (await test.request('PATCH', `/v1/nodes/${photos.id}`, { token, body: {} })).statusCode,
    ).toBe(400);

    const got = await test.request('GET', `/v1/nodes/${photos.id}`, { token });
    expect(got.json()).toMatchObject({ name: 'Zdjęcia', kind: 'folder' });
  });

  it('odrzuca nieprawidłowe nazwy i cudze albo nieistniejące foldery', async () => {
    for (const name of ['.', '..', 'a/b', 'a\\b', 'zła\u0001nazwa', ' ', 'x'.repeat(256)]) {
      const response = await test.request('POST', '/v1/folders', { token, body: { name } });
      expect(response.statusCode).toBe(400);
    }
    const file = (
      await uploadFile(test, token, Buffer.from('x'), { name: 'nie-folder.txt' })
    ).json<{ id: string }>();
    const underFile = await test.request('POST', '/v1/folders', {
      token,
      body: { name: 'A', parentId: file.id },
    });
    expect(underFile.json()).toMatchObject({ code: 'not_a_folder' });
    const missing = await test.request('POST', '/v1/folders', {
      token,
      body: { name: 'A', parentId: randomUUID() },
    });
    expect(missing.json()).toMatchObject({ code: 'node_not_found' });
    const other = await test.account.token(randomUUID());
    const foreign = (
      await test.request('POST', '/v1/folders', { token: other, body: { name: 'Cudzy' } })
    ).json<{ id: string }>();
    expect((await test.request('GET', `/v1/nodes/${foreign.id}`, { token })).statusCode).toBe(404);
    expect(
      (await test.request('GET', `/v1/nodes?parentId=${foreign.id}`, { token })).statusCode,
    ).toBe(404);
  });
});

describe('upload i pobieranie', () => {
  it('upload wieloczęściowy w dowolnej kolejności, SHA-256, SSE-S3, pobranie całości i zakresu', async () => {
    const content = randomBytes(PART_SIZE + 12345);
    const done = await uploadFile(test, token, content, { name: 'duży.bin' });
    expect(done.statusCode).toBe(201);
    const file = done.json<{ id: string; size: number; sha256: string }>();
    expect(file).toMatchObject({ size: content.length, sha256: sha(content), kind: 'file' });

    const full = await test.request('GET', `/v1/nodes/${file.id}/content`, { token });
    expect(full.statusCode).toBe(200);
    expect(full.rawPayload.equals(content)).toBe(true);
    expect(full.headers['content-disposition']).toBe("attachment; filename*=UTF-8''du%C5%BCy.bin");
    expect(full.headers.etag).toBe(`"${sha(content)}"`);

    const range = await test.request('GET', `/v1/nodes/${file.id}/content`, {
      token,
      headers: { range: 'bytes=10-19' },
    });
    expect(range.statusCode).toBe(206);
    expect(range.headers['content-range']).toBe(`bytes 10-19/${content.length}`);
    expect(range.rawPayload.equals(content.subarray(10, 20))).toBe(true);
    const suffix = await test.request('GET', `/v1/nodes/${file.id}/content`, {
      token,
      headers: { range: 'bytes=-5' },
    });
    expect(suffix.rawPayload.equals(content.subarray(content.length - 5))).toBe(true);
    const open = await test.request('GET', `/v1/nodes/${file.id}/content`, {
      token,
      headers: { range: `bytes=${content.length - 3}-` },
    });
    expect(open.rawPayload).toHaveLength(3);
    for (const header of [`bytes=${content.length}-`, 'bytes=5-2', 'bytes=-', 'items=0-1']) {
      const bad = await test.request('GET', `/v1/nodes/${file.id}/content`, {
        token,
        headers: { range: header },
      });
      expect(bad.statusCode).toBe(416);
    }

    // Obiekt w magazynie jest zaszyfrowany po stronie serwera (ADR-0024).
    const s3 = s3Client();
    const { ListObjectsV2Command } = await import('@aws-sdk/client-s3');
    const listed = await s3.send(
      new ListObjectsV2Command({ Bucket: test.config.S3_BUCKET, Prefix: `files/${user}/` }),
    );
    const head = await s3.send(
      new HeadObjectCommand({ Bucket: test.config.S3_BUCKET, Key: listed.Contents?.[0]?.Key }),
    );
    expect(head.ServerSideEncryption).toBe('AES256');
    s3.destroy();

    const folder = await test.request(
      'GET',
      `/v1/nodes/${(await test.request('POST', '/v1/folders', { token, body: { name: 'Pusty' } })).json<{ id: string }>().id}/content`,
      { token },
    );
    expect(folder.json()).toMatchObject({ code: 'not_a_file' });
  });

  it('wznawianie: stan części, walidacja części, brakujące części, przerwanie', async () => {
    const content = randomBytes(PART_SIZE + 10);
    const created = (
      await test.request('POST', '/v1/uploads', {
        token,
        body: { name: 'wznawiany.bin', size: content.length },
      })
    ).json<{ id: string; partCount: number }>();
    expect(created.partCount).toBe(2);
    const part2 = await test.request('PUT', `/v1/uploads/${created.id}/parts/2`, {
      token,
      raw: content.subarray(PART_SIZE),
    });
    expect(part2.json()).toEqual({ partNumber: 2, sha256: sha(content.subarray(PART_SIZE)) });
    // Ponowne wysłanie tej samej części jest idempotentne.
    await test.request('PUT', `/v1/uploads/${created.id}/parts/2`, {
      token,
      raw: content.subarray(PART_SIZE),
    });
    const status = await test.request('GET', `/v1/uploads/${created.id}`, { token });
    expect(status.json()).toMatchObject({ receivedParts: [2], status: 'open' });

    const incomplete = await test.request('POST', `/v1/uploads/${created.id}/complete`, { token });
    expect(incomplete.json()).toMatchObject({ code: 'upload_incomplete', missing: [1] });
    const wrongSize = await test.request('PUT', `/v1/uploads/${created.id}/parts/1`, {
      token,
      raw: Buffer.alloc(10),
    });
    expect(wrongSize.json()).toMatchObject({ code: 'invalid_part', expected: PART_SIZE });
    const outOfRange = await test.request('PUT', `/v1/uploads/${created.id}/parts/3`, {
      token,
      raw: Buffer.alloc(10),
    });
    expect(outOfRange.json()).toMatchObject({ code: 'invalid_part' });
    const noBody = await test.request('PUT', `/v1/uploads/${created.id}/parts/2`, { token });
    expect(noBody.statusCode).toBe(400);

    expect((await test.request('DELETE', `/v1/uploads/${created.id}`, { token })).statusCode).toBe(
      204,
    );
    expect(
      (await test.request('GET', `/v1/uploads/${created.id}`, { token })).json(),
    ).toMatchObject({
      code: 'upload_not_found',
    });
    const other = await test.account.token(randomUUID());
    const foreign = (
      await test.request('POST', '/v1/uploads', { token: other, body: { name: 'x', size: 1 } })
    ).json<{ id: string }>();
    expect((await test.request('GET', `/v1/uploads/${foreign.id}`, { token })).statusCode).toBe(
      404,
    );
  });

  it('pusty plik, nazwa zajęta przy zakończeniu, nieprawidłowy cel wersji', async () => {
    const empty = await uploadFile(test, token, Buffer.alloc(0), {
      name: 'pusty.txt',
      contentType: 'text/plain',
    });
    expect(empty.json()).toMatchObject({ size: 0, contentType: 'text/plain' });
    const emptyRange = await test.request(
      'GET',
      `/v1/nodes/${empty.json<{ id: string }>().id}/content`,
      { token, headers: { range: 'bytes=0-0' } },
    );
    expect(emptyRange.statusCode).toBe(416);

    const a = (
      await test.request('POST', '/v1/uploads', { token, body: { name: 'wyścig.txt', size: 3 } })
    ).json<{ id: string }>();
    await uploadFile(test, token, Buffer.from('abc'), { name: 'wyścig.txt' });
    await test.request('PUT', `/v1/uploads/${a.id}/parts/1`, { token, raw: Buffer.from('xyz') });
    const raced = await test.request('POST', `/v1/uploads/${a.id}/complete`, { token });
    expect(raced.json()).toMatchObject({ code: 'name_taken' });

    const folder = (
      await test.request('POST', '/v1/folders', { token, body: { name: 'Cel' } })
    ).json<{ id: string }>();
    const notFile = await test.request('POST', '/v1/uploads', {
      token,
      body: { name: 'x', size: 1, targetNodeId: folder.id },
    });
    expect(notFile.json()).toMatchObject({ code: 'not_a_file' });
    const badType = await test.request('POST', '/v1/uploads', {
      token,
      body: { name: 'x', size: 1, contentType: 'zły typ' },
    });
    expect(badType.statusCode).toBe(400);
  });

  it('ClamAV: plik EICAR jest odrzucany i nie zostaje w magazynie ani w koncie', async () => {
    const before = (await test.request('GET', '/v1/usage', { token })).json<{
      usedBytes: number;
    }>();
    const infected = await uploadFile(test, token, EICAR, { name: 'eicar.com' });
    expect(infected.statusCode).toBe(422);
    expect(infected.json()).toMatchObject({ code: 'file_infected' });
    expect(infected.json<{ signature: string }>().signature).toMatch(/Eicar/i);
    const root = (await test.request('GET', '/v1/nodes', { token })).json<{
      items: { name: string }[];
    }>();
    expect(root.items.some((item) => item.name === 'eicar.com')).toBe(false);
    expect((await test.request('GET', '/v1/usage', { token })).json()).toMatchObject({
      usedBytes: before.usedBytes,
    });
  });
});

describe('wersje', () => {
  it('nowa wersja, lista, pobranie starej wersji, przywrócenie', async () => {
    const v1 = Buffer.from('wersja pierwsza');
    const v2 = Buffer.from('wersja druga, dłuższa');
    const file = (
      await uploadFile(test, token, v1, { name: 'notatki.txt', contentType: 'text/plain' })
    ).json<{ id: string }>();
    const second = await uploadFile(test, token, v2, {
      targetNodeId: file.id,
      contentType: 'text/markdown',
    });
    expect(second.json()).toMatchObject({
      id: file.id,
      size: v2.length,
      contentType: 'text/markdown',
      name: 'notatki.txt',
    });

    const versions = (await test.request('GET', `/v1/nodes/${file.id}/versions`, { token })).json<{
      items: { id: string; current: boolean; expiresAt: string | null; size: number }[];
    }>().items;
    expect(versions).toHaveLength(2);
    const [current, previous] = versions as [(typeof versions)[0], (typeof versions)[0]];
    expect(current).toMatchObject({ current: true, expiresAt: null, size: v2.length });
    expect(previous.current).toBe(false);
    // Plan „plus” przechowuje historię 180 dni.
    const days = (new Date(previous.expiresAt as string).getTime() - Date.now()) / 86_400_000;
    expect(days).toBeGreaterThan(179);

    const old = await test.request('GET', `/v1/nodes/${file.id}/content?versionId=${previous.id}`, {
      token,
    });
    expect(old.rawPayload.equals(v1)).toBe(true);
    const restored = await test.request(
      'POST',
      `/v1/nodes/${file.id}/versions/${previous.id}/restore`,
      { token },
    );
    expect(
      restored
        .json<{ items: { id: string; current: boolean }[] }>()
        .items.find((item) => item.current)?.id,
    ).toBe(previous.id);
    const now = await test.request('GET', `/v1/nodes/${file.id}/content`, { token });
    expect(now.rawPayload.equals(v1)).toBe(true);
    // Przywrócenie bieżącej wersji niczego nie zmienia.
    await test.request('POST', `/v1/nodes/${file.id}/versions/${previous.id}/restore`, { token });

    const missing = await test.request(
      'POST',
      `/v1/nodes/${file.id}/versions/${randomUUID()}/restore`,
      { token },
    );
    expect(missing.json()).toMatchObject({ code: 'version_not_found' });
    expect(
      (
        await test.request('GET', `/v1/nodes/${file.id}/content?versionId=${randomUUID()}`, {
          token,
        })
      ).statusCode,
    ).toBe(404);
  });
});

describe('kosz i limity', () => {
  it('kosz z poddrzewem, przywrócenie, trwałe usunięcie zwalnia miejsce', async () => {
    const folder = (
      await test.request('POST', '/v1/folders', { token, body: { name: 'Do kosza' } })
    ).json<{ id: string }>();
    const content = randomBytes(1000);
    const file = (
      await uploadFile(test, token, content, { parentId: folder.id, name: 'w-środku.bin' })
    ).json<{ id: string }>();
    const usage = (await test.request('GET', '/v1/usage', { token })).json<{
      usedBytes: number;
      limitBytes: number;
    }>();
    expect(usage.limitBytes).toBe(200 * 1024 * 1024);

    expect((await test.request('DELETE', `/v1/nodes/${folder.id}`, { token })).statusCode).toBe(
      204,
    );
    expect((await test.request('GET', `/v1/nodes/${file.id}`, { token })).statusCode).toBe(404);
    const trash = (await test.request('GET', '/v1/trash', { token })).json<{
      items: { id: string }[];
    }>();
    expect(trash.items.map((item) => item.id)).toEqual([folder.id]);

    // Element z folderu w koszu nie może wrócić przed swoim folderem.
    await test.request('POST', `/v1/trash/${folder.id}/restore`, { token });
    await test.request('DELETE', `/v1/nodes/${file.id}`, { token });
    await test.request('DELETE', `/v1/nodes/${folder.id}`, { token });
    const blocked = await test.request('POST', `/v1/trash/${file.id}/restore`, { token });
    expect(blocked.json()).toMatchObject({ code: 'parent_trashed' });
    const listed = (await test.request('GET', '/v1/trash', { token })).json<{
      items: { id: string }[];
    }>();
    expect(listed.items.map((item) => item.id)).toEqual([folder.id, file.id]);

    const restored = await test.request('POST', `/v1/trash/${folder.id}/restore`, { token });
    expect(restored.json()).toMatchObject({ trashedAt: null });
    // Plik skasowany osobno wcześniej zostaje w koszu.
    expect((await test.request('GET', `/v1/nodes/${file.id}`, { token })).statusCode).toBe(404);
    const again = await test.request('POST', `/v1/trash/${file.id}/restore`, { token });
    expect(again.json()).toMatchObject({ id: file.id, trashedAt: null });
    const idempotent = await test.request('POST', `/v1/trash/${file.id}/restore`, { token });
    expect(idempotent.statusCode).toBe(200);

    expect((await test.request('DELETE', `/v1/trash/${folder.id}`, { token })).statusCode).toBe(
      204,
    );
    const after = (await test.request('GET', '/v1/usage', { token })).json<{ usedBytes: number }>();
    expect(after.usedBytes).toBe(usage.usedBytes - content.length);
    expect((await test.request('GET', '/v1/trash', { token })).json()).toEqual({ items: [] });
  });

  it('przywrócenie z kosza przy zajętej nazwie', async () => {
    const first = (
      await test.request('POST', '/v1/folders', { token, body: { name: 'Konflikt' } })
    ).json<{ id: string }>();
    await test.request('DELETE', `/v1/nodes/${first.id}`, { token });
    await test.request('POST', '/v1/folders', { token, body: { name: 'Konflikt' } });
    const restore = await test.request('POST', `/v1/trash/${first.id}/restore`, { token });
    expect(restore.json()).toMatchObject({ code: 'name_taken' });
  });

  it('limit rozmiaru pliku i miejsca w planie', async () => {
    const free = await test.account.token(randomUUID(), { plan: 'free' });
    const tooLarge = await test.request('POST', '/v1/uploads', {
      token: free,
      body: { name: 'x', size: 7 * 1024 * 1024 },
    });
    expect(tooLarge.statusCode).toBe(413);
    expect(tooLarge.json()).toMatchObject({ code: 'file_too_large' });
    const freeUser = randomUUID();
    const freeToken = await test.account.token(freeUser, { plan: 'free' });
    expect(
      (await uploadFile(test, freeToken, randomBytes(PART_SIZE + 1), { name: 'a' })).statusCode,
    ).toBe(201);
    const quota = await test.request('POST', '/v1/uploads', {
      token: freeToken,
      body: { name: 'b', size: PART_SIZE },
    });
    expect(quota.json()).toMatchObject({ code: 'quota_exceeded', limit: 10 * 1024 * 1024 });
    // Nieznany plan → limity planu darmowego.
    const unknown = await test.account.token(randomUUID(), { plan: 'legacy' });
    expect((await test.request('GET', '/v1/usage', { token: unknown })).json()).toMatchObject({
      limitBytes: 10 * 1024 * 1024,
    });
  });
});
