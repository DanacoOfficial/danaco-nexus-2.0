import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { gunzipSync } from 'node:zlib';
import { randomUUID } from 'node:crypto';
import { eq } from 'drizzle-orm';
import { startTestApp, type TestApp } from './app.js';
import { DEVICE, PASSWORD, client, login, registerVerified } from './helpers.js';
import { lastMailTo } from './mail.js';
import { TestIdp } from './oauth-idp.js';
import { PrivacyService } from '../src/privacy/privacy.service.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { auditEvents, sessions, users } from '../src/database/schema.js';

const idp = new TestIdp();
let testApp: TestApp;
let db: Database;

beforeAll(async () => {
  await idp.start();
  testApp = await startTestApp({
    OAUTH_ALLOW_INSECURE_ISSUERS: 'true',
    OAUTH_GOOGLE_CLIENT_ID: idp.clientId,
    OAUTH_GOOGLE_CLIENT_SECRET: idp.clientSecret,
    OAUTH_GOOGLE_ISSUER: idp.url,
  });
  db = testApp.app.get(DATABASE);
});
afterAll(async () => {
  await testApp.close();
  await idp.stop();
});

describe('eksport danych (RODO art. 15 i 20)', () => {
  it('tworzy archiwum bez sekretów, powiadamia e-mailem i udostępnia je tylko właścicielowi', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);

    const requested = await http.request('POST', '/v1/me/exports', { token: tokens.accessToken });
    expect(requested.statusCode).toBe(202);
    const { id } = requested.json<{ id: string; status: string }>();
    expect((await lastMailTo(email)).subject).toContain('Kopia Twoich danych');

    const list = await http.request('GET', '/v1/me/exports', { token: tokens.accessToken });
    expect(list.json<{ items: { id: string }[] }>().items.map((item) => item.id)).toEqual([id]);

    const download = await http.request('GET', `/v1/me/exports/${id}`, {
      token: tokens.accessToken,
    });
    expect(download.headers['content-type']).toBe('application/gzip');
    expect(download.headers['cache-control']).toBe('no-store');
    const archive = JSON.parse(gunzipSync(download.rawPayload).toString()) as Record<
      string,
      unknown
    >;
    expect(archive).toMatchObject({
      format: 'nexus-account-export/1',
      account: { email },
      subscription: { plan: 'free' },
    });
    expect((archive.sessions as unknown[]).length).toBe(1);
    expect((archive.securityEvents as { type: string }[]).map((event) => event.type)).toContain(
      'account.registered',
    );
    const serialized = JSON.stringify(archive);
    expect(serialized).not.toContain('argon2');
    expect(serialized).not.toContain(tokens.refreshToken);

    const stranger = await login(http, await registerVerified(http));
    const foreign = await http.request('GET', `/v1/me/exports/${id}`, {
      token: stranger.accessToken,
    });
    expect(foreign.json()).toMatchObject({ status: 404, code: 'export_not_found' });
    const missing = await http.request('GET', `/v1/me/exports/${randomUUID()}`, {
      token: tokens.accessToken,
    });
    expect(missing.statusCode).toBe(404);

    for (let attempt = 0; attempt < 2; attempt += 1) {
      await http.request('POST', '/v1/me/exports', { token: tokens.accessToken });
    }
    const limited = await http.request('POST', '/v1/me/exports', { token: tokens.accessToken });
    expect(limited.json()).toMatchObject({ status: 429, code: 'rate_limited' });
  });
});

describe('usunięcie konta (RODO art. 17)', () => {
  it('planuje usunięcie po haśle, kończy sesje, pozwala anulować i usuwa trwale po karencji', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);

    const noPassword = await http.request('DELETE', '/v1/me', {
      token: tokens.accessToken,
      body: {},
    });
    expect(noPassword.statusCode).toBe(401);
    const scheduled = await http.request('DELETE', '/v1/me', {
      token: tokens.accessToken,
      body: { password: PASSWORD },
    });
    expect(scheduled.statusCode).toBe(202);
    const { deletionScheduledAt } = scheduled.json<{ deletionScheduledAt: string }>();
    expect(new Date(deletionScheduledAt).getTime() - Date.now()).toBeGreaterThan(
      29 * 24 * 3600 * 1000,
    );
    expect((await lastMailTo(email)).subject).toContain('zostanie usunięte');
    const revoked = await http.request('GET', '/v1/me', { token: tokens.accessToken });
    expect(revoked.statusCode).toBe(401);

    const again = await login(http, email);
    const profile = await http.request('GET', '/v1/me', { token: again.accessToken });
    expect(profile.json().deletionScheduledAt).not.toBeNull();
    const cancel = await http.request('POST', '/v1/me/deletion/cancel', {
      token: again.accessToken,
    });
    expect(cancel.statusCode).toBe(204);
    const cancelTwice = await http.request('POST', '/v1/me/deletion/cancel', {
      token: again.accessToken,
    });
    expect(cancelTwice.json()).toMatchObject({ status: 409, code: 'deletion_not_scheduled' });

    await http.request('DELETE', '/v1/me', {
      token: again.accessToken,
      body: { password: PASSWORD },
    });
    const [user] = await db.select({ id: users.id }).from(users).where(eq(users.email, email));
    const userId = user?.id ?? '';
    const privacy = testApp.app.get(PrivacyService);
    expect(await privacy.purgeDue(new Date(Date.now() + 29 * 24 * 3600 * 1000))).toBe(0);
    expect(
      await privacy.purgeDue(new Date(Date.now() + 31 * 24 * 3600 * 1000)),
    ).toBeGreaterThanOrEqual(1);
    expect(await db.select().from(users).where(eq(users.id, userId))).toEqual([]);
    expect(await db.select().from(auditEvents).where(eq(auditEvents.userId, userId))).toEqual([]);
    await expect(privacy.collect(userId)).rejects.toMatchObject({ code: 'user_not_found' });
    await expect(
      privacy.scheduleDeletion(userId, { ip: undefined, userAgent: undefined }),
    ).rejects.toMatchObject({
      code: 'user_not_found',
    });
  });

  it('konto bez hasła potwierdza usunięcie świeżą sesją', async () => {
    const http = client(testApp.app);
    const start = await http.request('GET', '/v1/auth/oauth/google/start');
    const { code, state } = idp.authorize(String(start.headers.location), {
      sub: randomUUID(),
      email: `oauth-${randomUUID()}@nexus.test`,
      email_verified: true,
    });
    const callback = await http.request(
      'GET',
      `/v1/auth/oauth/google/callback?code=${code}&state=${state}`,
    );
    const handoff = new URLSearchParams(new URL(String(callback.headers.location)).hash.slice(1));
    const exchanged = await http.request('POST', '/v1/auth/oauth/exchange', {
      body: { code: handoff.get('code'), device: DEVICE },
    });
    expect(exchanged.statusCode, `${String(callback.headers.location)} ${exchanged.body}`).toBe(
      200,
    );
    const tokens = exchanged.json<{ tokens: { accessToken: string; sessionId: string } }>().tokens;

    await db
      .update(sessions)
      .set({ createdAt: new Date(Date.now() - 11 * 60 * 1000) })
      .where(eq(sessions.id, tokens.sessionId));
    const stale = await http.request('DELETE', '/v1/me', { token: tokens.accessToken, body: {} });
    expect(stale.json()).toMatchObject({ status: 401, code: 'reauthentication_required' });
    await db
      .update(sessions)
      .set({ createdAt: new Date() })
      .where(eq(sessions.id, tokens.sessionId));
    const fresh = await http.request('DELETE', '/v1/me', { token: tokens.accessToken, body: {} });
    expect(fresh.statusCode).toBe(202);
  });
});
