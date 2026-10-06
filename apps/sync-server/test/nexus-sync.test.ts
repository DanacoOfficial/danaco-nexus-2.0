import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { createServer, type Server } from 'node:http';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { randomUUID } from 'node:crypto';
import { eq } from 'drizzle-orm';
import { SignJWT, exportJWK, generateKeyPair, type CryptoKey } from 'jose';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import { createLogger } from '../src/common/logger.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { SYNC_MIGRATIONS_FOLDER } from '../src/database/migrate.js';
import { syncAccounts, syncEntities } from '../src/database/schema.js';
import { ConfigError } from '../src/config/config.js';
import { loadSyncConfig, type SyncConfig } from '../src/nexus-sync/config.js';
import { MemoryRateLimiter } from '../src/nexus-sync/memory-rate-limiter.js';
import { createSyncApp } from '../src/nexus-sync/sync-bootstrap.js';
import { CommitResponseType, DataTypeId } from '../src/sync/protocol.js';
import { RATE_LIMITS } from '../src/rate-limit/rate-limiter.js';
import { TEST_KEY } from './app.js';
import { createTestDatabase } from './database.js';
import { SyncTestClient, bookmarkSpecifics, lengthField } from './sync-client.js';

const ISSUER = 'https://nexus.test';
const SECRET = 'sekret-wywolan-nexusa-0123456789abcdef';
const KID = 'test-es256';

let app: NestFastifyApplication;
let db: Database;
let jwksServer: Server;
let privateKey: CryptoKey;
let otherKey: CryptoKey;
let env: Record<string, string>;
let secretDir: string;
const tokenCalls: { body: URLSearchParams; forwardedFor: string | string[] | undefined }[] = [];
const revokeCalls: URLSearchParams[] = [];

interface TokenOptions {
  sub?: string;
  issuer?: string;
  audience?: string | string[];
  scope?: string;
  typ?: string;
  expiresIn?: string;
  key?: CryptoKey;
}

function token(options: TokenOptions = {}): Promise<string> {
  return new SignJWT({ scope: options.scope ?? 'openid offline_access nexus.sync' })
    .setProtectedHeader({ alg: 'ES256', typ: options.typ ?? 'at+jwt', kid: KID })
    .setIssuer(options.issuer ?? ISSUER)
    .setAudience(options.audience ?? 'nexus-one-sync')
    .setSubject(options.sub ?? randomUUID())
    .setIssuedAt()
    .setExpirationTime(options.expiresIn ?? '15m')
    .sign(options.key ?? privateKey);
}

beforeAll(async () => {
  const pair = await generateKeyPair('ES256');
  privateKey = pair.privateKey;
  otherKey = (await generateKeyPair('ES256')).privateKey;
  const jwk = { ...(await exportJWK(pair.publicKey)), kid: KID, alg: 'ES256', use: 'sig' };
  jwksServer = createServer((request, response) => {
    let raw = '';
    request.on('data', (chunk: Buffer) => (raw += chunk.toString()));
    request.on('end', () => {
      const send = (status: number, body: unknown) => {
        response.writeHead(status, { 'content-type': 'application/json' });
        response.end(JSON.stringify(body));
      };
      if (request.url === '/.well-known/jwks.json') return send(200, { keys: [jwk] });
      if (request.url === '/oauth/token') {
        tokenCalls.push({
          body: new URLSearchParams(raw),
          forwardedFor: request.headers['x-forwarded-for'],
        });
        const refresh = new URLSearchParams(raw).get('refresh_token');
        if (refresh === 'niepoprawny') return send(400, { error: 'invalid_grant' });
        if (refresh === 'tekst') {
          response.writeHead(200, { 'content-type': 'text/plain' });
          return response.end('nie json');
        }
        // Odpowiedź z opóźnieniem: równoległe odświeżenia nakładają się w czasie.
        return setTimeout(
          () =>
            send(200, {
              access_token: 'dostep-1',
              expires_in: 900,
              refresh_token: `${refresh}-nastepny`,
            }),
          50,
        );
      }
      if (request.url === '/oauth/revoke') {
        revokeCalls.push(new URLSearchParams(raw));
        response.writeHead(200);
        return response.end();
      }
      if (request.url === '/oauth/userinfo') {
        return request.headers.authorization === 'Bearer dostep-1'
          ? send(200, { sub: 'konto', email: 'anna@nexus.test', name: 'Anna' })
          : send(401, { error: 'invalid_token' });
      }
      send(404, {});
    });
  });
  await new Promise<void>((resolve) => jwksServer.listen(0, '127.0.0.1', resolve));
  const address = jwksServer.address();
  const port = typeof address === 'object' && address !== null ? address.port : 0;
  secretDir = mkdtempSync(join(tmpdir(), 'nexus-sync-'));
  writeFileSync(join(secretDir, 'sekret'), `${SECRET}\n`);
  env = {
    NODE_ENV: 'test',
    NEXUS_ONE_SYNC_DATABASE_URL: await createTestDatabase(SYNC_MIGRATIONS_FOLDER),
    NEXUS_DATA_ENCRYPTION_KEYS: `k1:${TEST_KEY}`,
    NEXUS_ISSUER: ISSUER,
    NEXUS_JWKS_URL: `http://127.0.0.1:${port}/.well-known/jwks.json`,
    NEXUS_TOKEN_URL: `http://127.0.0.1:${port}/oauth/token`,
    NEXUS_USERINFO_URL: `http://127.0.0.1:${port}/oauth/userinfo`,
    NEXUS_REVOKE_URL: `http://127.0.0.1:${port}/oauth/revoke`,
    NEXUS_ONE_SYNC_SEKRET_FILE: join(secretDir, 'sekret'),
    LOG_LEVEL: 'fatal',
  };
  app = await createSyncApp(loadSyncConfig(env), createLogger('fatal'));
  await app.init();
  await app.getHttpAdapter().getInstance().ready();
  db = app.get(DATABASE);
});

afterAll(async () => {
  await app.close();
  await new Promise((resolve) => jwksServer.close(resolve));
});

const TYPES = [DataTypeId.NIGORI, DataTypeId.BOOKMARKS];

describe('serwer Sync na tokenach Danaco Nexus', () => {
  it('synchronizuje zakładkę między dwoma urządzeniami jednego konta Nexusa', async () => {
    const sub = randomUUID();
    const deviceA = new SyncTestClient({ app, token: await token({ sub }) });
    const initial = await deviceA.getUpdates(TYPES);
    const bookmarkBar = initial.get_updates?.entries.find(
      (entry) => entry.server_defined_unique_tag === 'bookmark_bar',
    );
    const committed = await deviceA.commit([
      {
        id_string: randomUUID(),
        parent_id_string: bookmarkBar?.id_string ?? '',
        version: 0,
        name: 'Nexus',
        specifics: bookmarkSpecifics('Nexus', 'https://danaco-nexus.pl/'),
        unique_position: lengthField(1, 'pos-1'),
        client_tag_hash: 'nexus-tag',
      },
    ]);
    expect(committed.commit?.entryResponse[0]?.response_type).toBe(CommitResponseType.SUCCESS);

    // Drugie urządzenie: token z dwoma odbiorcami (bez `resource`) i tym samym `sub`.
    const deviceB = new SyncTestClient({
      app,
      token: await token({ sub, audience: ['nexus-api', 'nexus-one-sync'] }),
    });
    const updates = await deviceB.getUpdates(TYPES);
    expect(updates.get_updates?.entries.some((entry) => entry.name === 'Nexus')).toBe(true);
    expect(updates.client_command?.set_sync_poll_interval).toBe(120);
  });

  it('przyjmuje schemat `OAuth` klienta Chromium', async () => {
    const response = await app.inject({
      method: 'POST',
      url: '/v1/sync/command/',
      headers: {
        authorization: `OAuth ${await token()}`,
        'content-type': 'application/octet-stream',
      },
      payload: Buffer.alloc(0),
    });
    expect(response.statusCode).toBe(400);
  });

  it.each([
    ['bez nagłówka', undefined],
    ['inny wystawca', { issuer: 'https://inny.test' }],
    ['inny odbiorca', { audience: 'nexus-api' }],
    ['typ JWT zamiast at+jwt', { typ: 'JWT' }],
    ['wygasły', { expiresIn: '-1m' }],
    ['podpis innym kluczem', { key: 'other' }],
    ['sub nie jest UUID', { sub: 'konto-1' }],
  ])('odrzuca token: %s', async (_name, options) => {
    const headers: Record<string, string> = { 'content-type': 'application/octet-stream' };
    if (options !== undefined) {
      const { key, ...rest } = options as TokenOptions & { key?: string };
      headers['authorization'] =
        `Bearer ${await token({ ...rest, ...(key === 'other' ? { key: otherKey } : {}) })}`;
    }
    const response = await app.inject({
      method: 'POST',
      url: '/v1/sync/command',
      headers,
      payload: Buffer.alloc(0),
    });
    expect(response.statusCode).toBe(401);
    expect(response.json()).toMatchObject({ code: 'invalid_token' });
  });

  it.each([
    ['inny zakres', 'openid nexus.assistant'],
    ['brak zakresu', null],
  ])('wymaga zakresu nexus.sync: %s', async (_name, scope) => {
    const signed =
      scope === null
        ? await new SignJWT({})
            .setProtectedHeader({ alg: 'ES256', typ: 'at+jwt', kid: KID })
            .setIssuer(ISSUER)
            .setAudience('nexus-one-sync')
            .setSubject(randomUUID())
            .setExpirationTime('15m')
            .sign(privateKey)
        : await token({ scope });
    const response = await app.inject({
      method: 'POST',
      url: '/v1/sync/command',
      headers: {
        authorization: `Bearer ${signed}`,
        'content-type': 'application/octet-stream',
        'x-request-id': 'zadanie-12345678',
      },
      payload: Buffer.alloc(0),
    });
    expect(response.statusCode).toBe(403);
    expect(response.json()).toMatchObject({ code: 'insufficient_scope' });
  });
});

describe('warstwa zgodności tokenów Chromium', () => {
  const refresh = (token: string | undefined, grantType = 'refresh_token') =>
    app.inject({
      method: 'POST',
      url: '/oauth2/v4/token',
      headers: {
        'content-type': 'application/x-www-form-urlencoded',
        'x-forwarded-for': '203.0.113.7',
      },
      payload: new URLSearchParams({
        grant_type: grantType,
        ...(token === undefined ? {} : { refresh_token: token }),
        client_id: '',
        client_secret: '',
        scope: 'https://www.googleapis.com/auth/chromesync',
      }).toString(),
    });

  it('łączy równoległe odświeżenia tym samym tokenem w jedno wywołanie Nexusa', async () => {
    tokenCalls.length = 0;
    const [first, second, third] = await Promise.all([
      refresh('rodzina-a'),
      refresh('rodzina-a'),
      refresh('rodzina-a'),
    ]);
    expect(tokenCalls).toHaveLength(1);
    expect(Object.fromEntries(tokenCalls[0]?.body ?? [])).toEqual({
      grant_type: 'refresh_token',
      refresh_token: 'rodzina-a',
      client_id: 'nexus-one-desktop',
    });
    expect(tokenCalls[0]?.forwardedFor).toBe('203.0.113.7');
    for (const response of [first, second, third]) {
      expect(response.statusCode).toBe(200);
      expect(response.headers['cache-control']).toBe('no-store');
      expect(response.json()).toEqual({
        access_token: 'dostep-1',
        expires_in: 900,
        refresh_token: 'rodzina-a-nastepny',
      });
    }
    // Po rotacji przeglądarka używa następnika — nowe wywołanie Nexusa.
    await refresh('rodzina-a-nastepny');
    expect(tokenCalls).toHaveLength(2);
  });

  it('przekazuje błędy Nexusa i odrzuca nieobsługiwane żądania', async () => {
    const invalid = await refresh('niepoprawny');
    expect(invalid.statusCode).toBe(400);
    expect(invalid.json()).toEqual({ error: 'invalid_grant' });
    expect((await refresh('tekst')).statusCode).toBe(502);
    expect((await refresh(undefined)).json()).toMatchObject({ error: 'invalid_request' });
    expect((await refresh('x', 'authorization_code')).json()).toMatchObject({
      error: 'unsupported_grant_type',
    });
    const empty = await app.inject({ method: 'POST', url: '/oauth2/v4/token' });
    expect(empty.json()).toMatchObject({ error: 'unsupported_grant_type' });
  });

  it('zgłasza niedostępność Nexusa jako błąd przejściowy', async () => {
    const offline = await createSyncApp(
      loadSyncConfig({ ...env, NEXUS_TOKEN_URL: 'http://127.0.0.1:1/oauth/token' }),
      createLogger('fatal'),
    );
    await offline.init();
    await offline.getHttpAdapter().getInstance().ready();
    const response = await offline.inject({
      method: 'POST',
      url: '/oauth2/v4/token',
      headers: { 'content-type': 'application/x-www-form-urlencoded' },
      payload: 'grant_type=refresh_token&refresh_token=r',
    });
    expect(response.statusCode).toBe(503);
    expect(response.json()).toEqual({ error: 'temporarily_unavailable' });
    await offline.close();
  });

  it('unieważnia token w Nexusie przy wylogowaniu i zapomina połączone odświeżenie', async () => {
    tokenCalls.length = 0;
    revokeCalls.length = 0;
    await refresh('rodzina-b');
    const revoke = (payload?: string) =>
      app.inject({
        method: 'POST',
        url: '/o/oauth2/revoke',
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        ...(payload === undefined ? {} : { payload }),
      });
    const revoked = await revoke('token=rodzina-b');
    expect(revoked.statusCode).toBe(200);
    expect(revoked.json()).toEqual({});
    expect(Object.fromEntries(revokeCalls[0] ?? [])).toEqual({
      token: 'rodzina-b',
      token_type_hint: 'refresh_token',
      client_id: 'nexus-one-desktop',
    });
    // Odświeżenie unieważnionym tokenem trafia do Nexusa zamiast do zapamiętanego wyniku.
    await refresh('rodzina-b');
    expect(tokenCalls).toHaveLength(2);
    expect((await revoke('token=')).json()).toMatchObject({ error: 'invalid_request' });
    expect((await revoke()).statusCode).toBe(400);
    expect(revokeCalls).toHaveLength(1);
  });

  it('przekazuje profil konta z userinfo Nexusa', async () => {
    const ok = await app.inject({
      method: 'GET',
      url: '/oauth2/v1/userinfo',
      headers: { authorization: 'OAuth dostep-1' },
    });
    expect(ok.statusCode).toBe(200);
    expect(ok.json()).toEqual({ sub: 'konto', email: 'anna@nexus.test', name: 'Anna' });
    expect(
      (
        await app.inject({
          method: 'GET',
          url: '/oauth2/v1/userinfo',
          headers: { authorization: 'Bearer inny' },
        })
      ).statusCode,
    ).toBe(401);
    expect((await app.inject({ method: 'GET', url: '/oauth2/v1/userinfo' })).statusCode).toBe(401);
  });
});

describe('wywołania wewnętrzne Nexusa', () => {
  async function accountWithData(): Promise<string> {
    const sub = randomUUID();
    const device = new SyncTestClient({ app, token: await token({ sub }) });
    await device.getUpdates(TYPES);
    return sub;
  }

  const remove = (sub: string, secret?: string) =>
    app.inject({
      method: 'POST',
      url: `/wewnetrzne/konta/${sub}/usun`,
      headers: secret === undefined ? {} : { 'x-nexus-one-sekret': secret },
    });

  it('usuwa dane Sync konta i jest idempotentne', async () => {
    const sub = await accountWithData();
    expect(
      (await db.select().from(syncEntities).where(eq(syncEntities.userId, sub))).length,
    ).toBeGreaterThan(0);
    expect((await remove(sub, SECRET)).statusCode).toBe(204);
    expect(await db.select().from(syncEntities).where(eq(syncEntities.userId, sub))).toEqual([]);
    expect(await db.select().from(syncAccounts).where(eq(syncAccounts.userId, sub))).toEqual([]);
    expect((await remove(sub, SECRET)).statusCode).toBe(204);
  });

  it('odrzuca brak i zły sekret oraz nieprawidłowy identyfikator', async () => {
    const sub = await accountWithData();
    expect((await remove(sub)).statusCode).toBe(403);
    expect((await remove(sub, 'zly-sekret')).statusCode).toBe(403);
    expect((await remove('konto-1', SECRET)).statusCode).toBe(400);
    expect((await db.select().from(syncAccounts).where(eq(syncAccounts.userId, sub))).length).toBe(
      1,
    );
  });
});

describe('sondy zdrowia', () => {
  it('zgłasza proces i bazę', async () => {
    expect((await app.inject({ method: 'GET', url: '/health/live' })).json()).toEqual({
      status: 'ok',
    });
    expect((await app.inject({ method: 'GET', url: '/health/ready' })).statusCode).toBe(200);
  });

  it('zgłasza niedostępną bazę', async () => {
    const broken = await createSyncApp(
      loadSyncConfig({ ...env, NEXUS_ONE_SYNC_DATABASE_URL: 'postgres://brak@127.0.0.1:1/brak' }),
      createLogger('fatal'),
    );
    await broken.init();
    await broken.getHttpAdapter().getInstance().ready();
    expect((await broken.inject({ method: 'GET', url: '/health/ready' })).statusCode).toBe(503);
    await broken.close();
  });
});

describe('konfiguracja trybu Sync', () => {
  it('wylicza adres JWKS z wystawcy i czyta sekret bez końca wiersza', () => {
    const urls = new Set([
      'NEXUS_JWKS_URL',
      'NEXUS_TOKEN_URL',
      'NEXUS_USERINFO_URL',
      'NEXUS_REVOKE_URL',
    ]);
    const withoutUrls = Object.fromEntries(Object.entries(env).filter(([name]) => !urls.has(name)));
    const config: SyncConfig = loadSyncConfig(withoutUrls);
    expect(config.NEXUS_JWKS_URL).toBe('https://nexus.test/.well-known/jwks.json');
    expect(config.NEXUS_TOKEN_URL).toBe('https://nexus.test/oauth/token');
    expect(config.NEXUS_USERINFO_URL).toBe('https://nexus.test/oauth/userinfo');
    expect(config.NEXUS_REVOKE_URL).toBe('https://nexus.test/oauth/revoke');
    expect(config.NEXUS_CLIENT_ID).toBe('nexus-one-desktop');
    expect(config.NEXUS_ONE_SYNC_SEKRET).toBe(SECRET);
    expect(config.HOST).toBe('127.0.0.1');
    expect(config.DATABASE_URL).toBe(env['NEXUS_ONE_SYNC_DATABASE_URL']);
  });

  it('zatrzymuje start przy złej konfiguracji', () => {
    expect(() => loadSyncConfig({ ...env, NEXUS_ISSUER: 'nie-adres' })).toThrow(ConfigError);
    expect(() =>
      loadSyncConfig({ ...env, NEXUS_ONE_SYNC_SEKRET_FILE: join(secretDir, 'brak') }),
    ).toThrow(/nie można odczytać/);
    writeFileSync(join(secretDir, 'krotki'), 'krotki');
    expect(() =>
      loadSyncConfig({ ...env, NEXUS_ONE_SYNC_SEKRET_FILE: join(secretDir, 'krotki') }),
    ).toThrow(/krótszy niż 32/);
  });
});

describe('limit zapytań w pamięci', () => {
  it('odrzuca nadmiar w oknie i przepuszcza po jego upływie', async () => {
    let now = 1_000_000;
    const limiter = new MemoryRateLimiter(() => now);
    const rule = { ...RATE_LIMITS.sync, limit: 2, windowSeconds: 60 };
    await limiter.consume(rule, 'a');
    now += 10_000;
    await limiter.consume(rule, 'a');
    await expect(limiter.consume(rule, 'a')).rejects.toMatchObject({
      status: 429,
      extensions: { retryAfter: 50 },
    });
    await limiter.consume(rule, 'b');
    now += 51_000;
    await expect(limiter.consume(rule, 'a')).resolves.toBeUndefined();
  });
});
