import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomBytes, randomUUID } from 'node:crypto';
import { eq } from 'drizzle-orm';
import { startTestApp, uploadFile, type TestApp } from './app.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { fileVersions, nodes, shares, uploads } from '../src/database/schema.js';
import { NodesService } from '../src/files/nodes.service.js';
import { UploadsService } from '../src/files/uploads.service.js';
import { VersionsService } from '../src/files/versions.service.js';
import { BACKUPS_KEPT, BACKUP_FOLDER } from '../src/backups/backups.service.js';
import { SHARE_PASSWORD_MAX_ATTEMPTS, shareLockDuration } from '../src/shares/shares.service.js';

let test: TestApp;
let user: string;
let token: string;

beforeAll(async () => {
  test = await startTestApp();
  user = randomUUID();
  token = await test.account.token(user, { plan: 'plus' });
});
afterAll(() => test.close());

const webp = (size = 64) => {
  const body = randomBytes(size);
  body.write('RIFF', 0, 'latin1');
  body.write('WEBP', 8, 'latin1');
  return body;
};

describe('udostępnianie', () => {
  it('link do pliku: opis, pobranie, zakres, licznik, odwołanie', async () => {
    const content = randomBytes(2048);
    const file = (
      await uploadFile(test, token, content, { name: 'raport.pdf', contentType: 'application/pdf' })
    ).json<{ id: string }>();
    const created = await test.request('POST', '/v1/shares', { token, body: { nodeId: file.id } });
    expect(created.statusCode).toBe(201);
    const share = created.json<{ id: string; token: string; permission: string }>();
    expect(share).toMatchObject({
      permission: 'download',
      passwordProtected: false,
      expiresAt: null,
    });

    const described = await test.request('GET', `/v1/public/shares/${share.token}`);
    expect(described.json()).toMatchObject({
      permission: 'download',
      node: { name: 'raport.pdf' },
      children: [],
    });
    const downloaded = await test.request('GET', `/v1/public/shares/${share.token}/content`);
    expect(downloaded.rawPayload.equals(content)).toBe(true);
    const ranged = await test.request('GET', `/v1/public/shares/${share.token}/content`, {
      headers: { range: 'bytes=0-9' },
    });
    expect(ranged.statusCode).toBe(206);

    const listed = (await test.request('GET', `/v1/shares?nodeId=${file.id}`, { token })).json<{
      items: { downloadCount: number }[];
    }>();
    expect(listed.items[0]?.downloadCount).toBe(2);
    // Token linku nie jest przechowywany ani zwracany ponownie.
    expect(JSON.stringify(listed)).not.toContain(share.token);

    expect((await test.request('DELETE', `/v1/shares/${share.id}`, { token })).statusCode).toBe(
      204,
    );
    expect((await test.request('DELETE', `/v1/shares/${share.id}`, { token })).statusCode).toBe(
      404,
    );
    expect((await test.request('GET', `/v1/public/shares/${share.token}`)).statusCode).toBe(404);
    expect((await test.request('GET', '/v1/public/shares/krotki')).statusCode).toBe(400);
  });

  it('hasło, tylko podgląd, wygaśnięcie, folder z elementami, kosz', async () => {
    const folder = (
      await test.request('POST', '/v1/folders', { token, body: { name: 'Wspólny' } })
    ).json<{ id: string }>();
    const inside = (
      await uploadFile(test, token, Buffer.from('w folderze'), {
        parentId: folder.id,
        name: 'a.txt',
      })
    ).json<{ id: string }>();
    const outside = (await uploadFile(test, token, Buffer.from('poza'), { name: 'b.txt' })).json<{
      id: string;
    }>();

    const protectedShare = (
      await test.request('POST', '/v1/shares', {
        token,
        body: { nodeId: folder.id, password: 'tajne-haslo-1' },
      })
    ).json<{ token: string; passwordProtected: boolean }>();
    expect(protectedShare.passwordProtected).toBe(true);
    const url = `/v1/public/shares/${protectedShare.token}`;
    expect((await test.request('GET', url)).json()).toMatchObject({
      code: 'share_password_required',
    });
    expect(
      (await test.request('GET', url, { headers: { 'x-share-password': 'złe-hasło' } })).statusCode,
    ).toBe(403);
    const opened = await test.request('GET', url, {
      headers: { 'x-share-password': 'tajne-haslo-1' },
    });
    expect(opened.json<{ children: { id: string }[] }>().children.map((child) => child.id)).toEqual(
      [inside.id],
    );
    const item = await test.request('GET', `${url}/content?itemId=${inside.id}`, {
      headers: { 'x-share-password': 'tajne-haslo-1' },
    });
    expect(item.payload).toBe('w folderze');
    const escape = await test.request('GET', `${url}/content?itemId=${outside.id}`, {
      headers: { 'x-share-password': 'tajne-haslo-1' },
    });
    expect(escape.statusCode).toBe(404);
    const folderItself = await test.request('GET', `${url}/content?itemId=${folder.id}`, {
      headers: { 'x-share-password': 'tajne-haslo-1' },
    });
    expect(folderItself.json()).toMatchObject({ code: 'not_a_file' });

    const viewOnly = (
      await test.request('POST', '/v1/shares', {
        token,
        body: { nodeId: inside.id, permission: 'view' },
      })
    ).json<{ token: string }>();
    expect(
      (await test.request('GET', `/v1/public/shares/${viewOnly.token}/content`)).json(),
    ).toMatchObject({
      code: 'share_view_only',
    });

    const past = await test.request('POST', '/v1/shares', {
      token,
      body: { nodeId: inside.id, expiresAt: new Date(Date.now() - 1000).toISOString() },
    });
    expect(past.json()).toMatchObject({ code: 'invalid_expiry' });
    const soon = (
      await test.request('POST', '/v1/shares', {
        token,
        body: { nodeId: inside.id, expiresAt: new Date(Date.now() + 60_000).toISOString() },
      })
    ).json<{ id: string; token: string }>();
    const db = test.app.get<Database>(DATABASE);
    await db
      .update(shares)
      .set({ expiresAt: new Date(Date.now() - 1) })
      .where(eq(shares.id, soon.id));
    expect((await test.request('GET', `/v1/public/shares/${soon.token}`)).statusCode).toBe(404);

    await test.request('DELETE', `/v1/nodes/${inside.id}`, { token });
    expect((await test.request('GET', `/v1/public/shares/${viewOnly.token}`)).statusCode).toBe(404);

    const other = await test.account.token(randomUUID());
    expect(
      (await test.request('POST', '/v1/shares', { token: other, body: { nodeId: folder.id } }))
        .statusCode,
    ).toBe(404);
    expect(
      (await test.request('GET', `/v1/shares?nodeId=${folder.id}`, { token: other })).statusCode,
    ).toBe(404);
  });

  it('blokada hasła po serii błędnych prób, zerowanie licznika po poprawnym haśle', async () => {
    const file = (await uploadFile(test, token, Buffer.from('chronione'), { name: 'c.txt' })).json<{
      id: string;
    }>();
    const share = (
      await test.request('POST', '/v1/shares', {
        token,
        body: { nodeId: file.id, password: 'poprawne-haslo' },
      })
    ).json<{ id: string; token: string }>();
    const url = `/v1/public/shares/${share.token}`;
    const attempt = (password: string) =>
      test.request('GET', url, { headers: { 'x-share-password': password } });
    const db = test.app.get<Database>(DATABASE);

    // Poprawne hasło przed progiem zeruje licznik.
    expect((await attempt('złe')).statusCode).toBe(403);
    expect((await attempt('poprawne-haslo')).statusCode).toBe(200);
    const [reset] = await db.select().from(shares).where(eq(shares.id, share.id));
    expect(reset?.failedPasswordAttempts).toBe(0);

    for (let index = 0; index < SHARE_PASSWORD_MAX_ATTEMPTS; index += 1) {
      expect((await attempt('złe')).statusCode).toBe(403);
    }
    // Zablokowany link odrzuca nawet poprawne hasło, bez weryfikacji Argon2.
    const locked = await attempt('poprawne-haslo');
    expect(locked.statusCode).toBe(429);
    expect(locked.json()).toMatchObject({ code: 'share_password_locked' });
    expect(locked.json<{ retryAfter: number }>().retryAfter).toBeGreaterThan(0);

    await db
      .update(shares)
      .set({ passwordLockedUntil: new Date(Date.now() - 1) })
      .where(eq(shares.id, share.id));
    expect((await attempt('poprawne-haslo')).statusCode).toBe(200);
    const [unlocked] = await db.select().from(shares).where(eq(shares.id, share.id));
    expect(unlocked).toMatchObject({ failedPasswordAttempts: 0, passwordLockedUntil: null });
  });

  it('czas blokady rośnie wykładniczo do limitu doby', () => {
    expect(shareLockDuration(SHARE_PASSWORD_MAX_ATTEMPTS - 1)).toBe(0);
    expect(shareLockDuration(SHARE_PASSWORD_MAX_ATTEMPTS)).toBe(60_000);
    expect(shareLockDuration(SHARE_PASSWORD_MAX_ATTEMPTS + 2)).toBe(240_000);
    expect(shareLockDuration(SHARE_PASSWORD_MAX_ATTEMPTS + 40)).toBe(86_400_000);
  });
});

describe('kopie zapasowe profilu', () => {
  it('upload, rejestracja, rotacja do N ostatnich, lista i usunięcie', async () => {
    const target = { deviceName: 'Laptop', profileName: 'Praca' };
    const ids: string[] = [];
    for (let index = 0; index <= BACKUPS_KEPT; index += 1) {
      const content = randomBytes(100 + index);
      const begun = await test.request('POST', '/v1/backups', {
        token,
        body: { ...target, size: content.length },
      });
      expect(begun.statusCode).toBe(201);
      const upload = begun.json<{ id: string }>();
      await test.request('PUT', `/v1/uploads/${upload.id}/parts/1`, { token, raw: content });
      const committed = await test.request('POST', `/v1/backups/${upload.id}/commit`, {
        token,
        body: target,
      });
      expect(committed.json()).toMatchObject({ ...target, size: content.length });
      ids.push(committed.json<{ id: string }>().id);
    }
    const listed = (await test.request('GET', '/v1/backups', { token })).json<{
      items: { id: string }[];
    }>();
    expect(listed.items).toHaveLength(BACKUPS_KEPT);
    expect(listed.items.map((item) => item.id)).not.toContain(ids[0]);

    const root = (await test.request('GET', '/v1/nodes', { token })).json<{
      items: { name: string }[];
    }>();
    expect(root.items.filter((item) => item.name === BACKUP_FOLDER)).toHaveLength(1);

    expect((await test.request('DELETE', `/v1/backups/${ids[1]}`, { token })).statusCode).toBe(204);
    expect((await test.request('DELETE', `/v1/backups/${ids[1]}`, { token })).statusCode).toBe(404);
    expect(
      (await test.request('GET', '/v1/backups', { token })).json<{ items: unknown[] }>().items,
    ).toHaveLength(BACKUPS_KEPT - 1);
  });
});

describe('awatary (API wewnętrzne)', () => {
  it('zapis, odczyt i usunięcie tokenem usługowym dla właściwego konta', async () => {
    const account = randomUUID();
    const service = await test.account.token(account, {
      audience: 'nexus-internal',
      scope: 'cloud:avatar',
    });
    const image = webp();
    const put = await test.request('PUT', `/internal/v1/avatars/${account}`, {
      token: service,
      raw: image,
      contentType: 'image/webp',
    });
    expect(put.json()).toEqual({ key: `avatars/${account}.webp` });
    const got = await test.request('GET', `/internal/v1/avatars/${account}`, { token: service });
    expect(got.headers['content-type']).toBe('image/webp');
    expect(got.rawPayload.equals(image)).toBe(true);
    await test.request('PUT', `/internal/v1/avatars/${account}`, {
      token: service,
      raw: webp(80),
      contentType: 'image/webp',
    });

    const notWebp = await test.request('PUT', `/internal/v1/avatars/${account}`, {
      token: service,
      raw: randomBytes(64),
      contentType: 'image/webp',
    });
    expect(notWebp.json()).toMatchObject({ code: 'invalid_avatar' });
    const empty = await test.request('PUT', `/internal/v1/avatars/${account}`, { token: service });
    expect(empty.statusCode).toBe(400);

    const otherAccount = await test.request('GET', `/internal/v1/avatars/${randomUUID()}`, {
      token: service,
    });
    expect(otherAccount.statusCode).toBe(403);
    const userToken = await test.account.token(account, { scope: 'cloud:avatar' });
    expect(
      (await test.request('GET', `/internal/v1/avatars/${account}`, { token: userToken }))
        .statusCode,
    ).toBe(401);

    expect(
      (await test.request('DELETE', `/internal/v1/avatars/${account}`, { token: service }))
        .statusCode,
    ).toBe(204);
    expect(
      (await test.request('DELETE', `/internal/v1/avatars/${account}`, { token: service }))
        .statusCode,
    ).toBe(404);
    expect(
      (await test.request('GET', `/internal/v1/avatars/${account}`, { token: service })).statusCode,
    ).toBe(404);
  });
});

describe('konserwacja', () => {
  it('przerywa przeterminowane uploady, czyści kosz i przedawnione wersje', async () => {
    const db = test.app.get<Database>(DATABASE);
    const owner = randomUUID();
    const ownerToken = await test.account.token(owner, { plan: 'plus' });

    const stale = (
      await test.request('POST', '/v1/uploads', {
        token: ownerToken,
        body: { name: 'stary', size: 5 },
      })
    ).json<{ id: string }>();
    await db
      .update(uploads)
      .set({ expiresAt: new Date(Date.now() - 1000) })
      .where(eq(uploads.id, stale.id));
    expect(await test.app.get(UploadsService).abortExpired()).toBeGreaterThanOrEqual(1);
    const [row] = await db.select().from(uploads).where(eq(uploads.id, stale.id));
    expect(row?.status).toBe('aborted');

    const folder = (
      await test.request('POST', '/v1/folders', { token: ownerToken, body: { name: 'Stary kosz' } })
    ).json<{ id: string }>();
    await uploadFile(test, ownerToken, Buffer.from('treść'), {
      parentId: folder.id,
      name: 'x.txt',
    });
    await test.request('DELETE', `/v1/nodes/${folder.id}`, { token: ownerToken });
    const future = new Date(Date.now() + 31 * 86_400_000);
    expect(await test.app.get(NodesService).purgeTrash(30, future)).toBeGreaterThanOrEqual(1);
    expect(await db.select().from(nodes).where(eq(nodes.id, folder.id))).toEqual([]);

    const file = (
      await uploadFile(test, ownerToken, Buffer.from('v1'), { name: 'wersje.txt' })
    ).json<{ id: string }>();
    await uploadFile(test, ownerToken, Buffer.from('v2 dłuższa'), { targetNodeId: file.id });
    const beforeUsage = (await test.request('GET', '/v1/usage', { token: ownerToken })).json<{
      usedBytes: number;
    }>().usedBytes;
    expect(
      await test.app.get(VersionsService).purgeExpired(new Date(Date.now() + 200 * 86_400_000)),
    ).toBeGreaterThanOrEqual(1);
    expect(
      await db.select().from(fileVersions).where(eq(fileVersions.nodeId, file.id)),
    ).toHaveLength(1);
    const afterUsage = (await test.request('GET', '/v1/usage', { token: ownerToken })).json<{
      usedBytes: number;
    }>().usedBytes;
    expect(afterUsage).toBe(beforeUsage - 2);
  });
});
