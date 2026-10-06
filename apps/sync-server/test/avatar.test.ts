import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import sharp from 'sharp';
import { createLocalJWKSet, jwtVerify } from 'jose';
import { startTestApp, type TestApp } from './app.js';
import { client, login, registerVerified } from './helpers.js';

/** Atrapa wewnętrznego API Nexus Cloud dla awatarów; weryfikuje token usługowy przez JWKS Account. */
class FakeCloud {
  private server!: Server;
  url = '';
  stored = new Map<string, Buffer>();
  lastToken: string | undefined;
  failWrites = false;
  failDeletes = false;

  async start() {
    this.server = createServer((request, response) => {
      const chunks: Buffer[] = [];
      request.on('data', (chunk: Buffer) => chunks.push(chunk));
      request.on('end', () => {
        this.lastToken = request.headers.authorization?.replace('Bearer ', '');
        const userId = (request.url ?? '').split('/').at(-1) ?? '';
        if (request.method === 'PUT') {
          if (this.failWrites) {
            response.writeHead(500).end();
            return;
          }
          this.stored.set(userId, Buffer.concat(chunks));
          response.writeHead(200, { 'content-type': 'application/json' });
          response.end(JSON.stringify({ key: `avatars/${userId}.webp` }));
        } else if (request.method === 'GET') {
          const image = this.stored.get(userId);
          response.writeHead(image === undefined ? 404 : 200, { 'content-type': 'image/webp' });
          response.end(image);
        } else if (this.failDeletes) {
          response.writeHead(500).end();
        } else {
          response.writeHead(this.stored.delete(userId) ? 204 : 404).end();
        }
      });
    });
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve));
    this.url = `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`;
  }

  stop() {
    return new Promise<void>((resolve) => this.server.close(() => resolve()));
  }
}

const cloud = new FakeCloud();
let testApp: TestApp;

beforeAll(async () => {
  await cloud.start();
  testApp = await startTestApp({ CLOUD_INTERNAL_URL: cloud.url });
});
afterAll(async () => {
  await testApp.close();
  await cloud.stop();
});

const png = (width: number, height: number) =>
  sharp({ create: { width, height, channels: 3, background: '#7b5cff' } })
    .withMetadata({ exif: { IFD0: { Copyright: 'GPS-sekret' } } })
    .png()
    .toBuffer();

describe('awatar', () => {
  it('przetwarza obraz do 512×512 WebP bez metadanych i zapisuje go w Nexus Cloud', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const userId = (await http.request('GET', '/v1/me', { token: tokens.accessToken })).json<{
      id: string;
    }>().id;

    const upload = await testApp.app.inject({
      method: 'PUT',
      url: '/v1/me/avatar',
      headers: { authorization: `Bearer ${tokens.accessToken}`, 'content-type': 'image/png' },
      payload: await png(1200, 800),
    });
    expect(upload.statusCode).toBe(204);
    const stored = cloud.stored.get(userId);
    const metadata = await sharp(stored).metadata();
    expect(metadata).toMatchObject({ format: 'webp', width: 512, height: 512 });
    expect(metadata.exif).toBeUndefined();

    const jwks = await http.request('GET', '/.well-known/jwks.json');
    const { payload } = await jwtVerify(cloud.lastToken ?? '', createLocalJWKSet(jwks.json()), {
      audience: 'nexus-internal',
    });
    expect(payload).toMatchObject({ sub: userId, scope: 'cloud:avatar' });

    expect(
      (await http.request('GET', '/v1/me', { token: tokens.accessToken })).json().hasAvatar,
    ).toBe(true);
    const download = await http.request('GET', '/v1/me/avatar', { token: tokens.accessToken });
    expect(download.headers['content-type']).toBe('image/webp');
    expect(download.rawPayload.equals(stored ?? Buffer.alloc(0))).toBe(true);

    const removed = await http.request('DELETE', '/v1/me/avatar', { token: tokens.accessToken });
    expect(removed.statusCode).toBe(204);
    expect(
      (await http.request('GET', '/v1/me', { token: tokens.accessToken })).json().hasAvatar,
    ).toBe(false);
    expect(
      (await http.request('GET', '/v1/me/avatar', { token: tokens.accessToken })).json(),
    ).toMatchObject({
      status: 404,
      code: 'avatar_not_found',
    });
    expect(
      (await http.request('DELETE', '/v1/me/avatar', { token: tokens.accessToken })).statusCode,
    ).toBe(204);
  });

  it('odrzuca pliki, które nie są obrazem, obrazy zbyt duże i obsługuje awarię Cloud', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const put = (payload: Buffer, type = 'image/png') =>
      testApp.app.inject({
        method: 'PUT',
        url: '/v1/me/avatar',
        headers: { authorization: `Bearer ${tokens.accessToken}`, 'content-type': type },
        payload,
      });
    expect(
      (await put(Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"/>'), 'image/svg+xml')).json(),
    ).toMatchObject({
      status: 400,
      code: 'invalid_image',
    });
    expect((await put(Buffer.from('to nie jest obraz'))).json()).toMatchObject({
      code: 'invalid_image',
    });
    const huge = await sharp({
      create: { width: 8000, height: 6000, channels: 3, background: '#000' },
    })
      .png({ compressionLevel: 9 })
      .toBuffer();
    expect((await put(huge)).json()).toMatchObject({ code: 'invalid_image' });
    expect((await put(Buffer.alloc(6 * 1024 * 1024))).statusCode).toBe(413);

    expect((await put(Buffer.alloc(0))).json()).toMatchObject({ code: 'invalid_image' });

    cloud.failWrites = true;
    const down = await put(await png(100, 100));
    cloud.failWrites = false;
    expect(down.json()).toMatchObject({ status: 502, code: 'cloud_unavailable' });

    // Cloud utracił plik albo odrzuca usunięcie — Account zgłasza błąd, zamiast udawać sukces.
    expect((await put(await png(100, 100))).statusCode).toBe(204);
    cloud.stored.clear();
    expect(
      (await http.request('GET', '/v1/me/avatar', { token: tokens.accessToken })).json(),
    ).toMatchObject({
      code: 'cloud_unavailable',
    });
    cloud.failDeletes = true;
    const deleteFailed = await http.request('DELETE', '/v1/me/avatar', {
      token: tokens.accessToken,
    });
    cloud.failDeletes = false;
    expect(deleteFailed.json()).toMatchObject({ code: 'cloud_unavailable' });
  });

  it('zgłasza niedostępność Cloud, gdy usługa nie odpowiada', async () => {
    const offline = await startTestApp({ CLOUD_INTERNAL_URL: 'http://127.0.0.1:1' });
    try {
      const http = client(offline.app);
      const tokens = await login(http, await registerVerified(http));
      const response = await offline.app.inject({
        method: 'PUT',
        url: '/v1/me/avatar',
        headers: { authorization: `Bearer ${tokens.accessToken}`, 'content-type': 'image/png' },
        payload: await png(64, 64),
      });
      expect(response.json()).toMatchObject({ code: 'cloud_unavailable' });
    } finally {
      await offline.close();
    }
  });
});
