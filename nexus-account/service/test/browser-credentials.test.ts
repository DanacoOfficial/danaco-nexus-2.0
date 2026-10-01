import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startTestApp, type TestApp } from './app.js';
import { DEVICE, client, login, registerVerified } from './helpers.js';
import { SyncTestClient } from './sync-client.js';
import { DataTypeId } from '../src/sync/protocol.js';

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

const exchange = (form: Record<string, string>) =>
  testApp.app.inject({
    method: 'POST',
    url: '/oauth2/v4/token',
    headers: { 'content-type': 'application/x-www-form-urlencoded' },
    payload: new URLSearchParams(form).toString(),
  });

describe('poświadczenia przeglądarki (ADR-0023)', () => {
  it('wymienia poświadczenie na token w formacie Google, zasila userinfo i synchronizację', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const portal = await login(http, email);
    const issued = await http.request('POST', '/v1/me/browser-credentials', {
      token: portal.accessToken,
      body: { device: { ...DEVICE, name: 'Nexus One · Linux', platform: 'linux' } },
    });
    expect(issued.statusCode).toBe(201);
    const { credential, accountId, sessionId } = issued.json<{
      credential: string;
      accountId: string;
      sessionId: string;
    }>();

    const token = await exchange({
      grant_type: 'refresh_token',
      refresh_token: credential,
      client_id: 'nexus-one',
      scope:
        'https://www.googleapis.com/auth/chromesync https://www.googleapis.com/auth/userinfo.email unknown',
    });
    expect(token.statusCode).toBe(200);
    expect(token.headers['cache-control']).toBe('no-store');
    const body = token.json<{
      access_token: string;
      expires_in: number;
      token_type: string;
      scope: string;
    }>();
    expect(body).toMatchObject({ token_type: 'Bearer', expires_in: 600, scope: 'sync account' });

    const info = await http.request('GET', '/oauth2/v1/userinfo', { token: body.access_token });
    expect(info.json()).toMatchObject({ id: accountId, email, verified_email: true });
    // Klient Gaia Chromium (GaiaOAuthClient::GetUserInfo) używa schematu `OAuth` zamiast `Bearer`.
    const gaiaStyle = await http.request('GET', '/oauth2/v1/userinfo', {
      headers: { authorization: `OAuth ${body.access_token}` },
    });
    expect(gaiaStyle.json()).toMatchObject({ id: accountId });
    const unknownScheme = await http.request('GET', '/oauth2/v1/userinfo', {
      headers: { authorization: `Basic ${body.access_token}` },
    });
    expect(unknownScheme.statusCode).toBe(401);

    const sync = new SyncTestClient({ app: testApp.app, token: body.access_token });
    expect((await sync.getUpdates([DataTypeId.BOOKMARKS])).error_code).toBe(0);

    // Token tylko z zakresem sync nie otwiera API konta.
    const syncOnly = await exchange({
      grant_type: 'refresh_token',
      refresh_token: credential,
      scope: 'https://www.googleapis.com/auth/chromesync',
    });
    const narrow = syncOnly.json<{ access_token: string }>().access_token;
    expect((await http.request('GET', '/v1/me', { token: narrow })).json()).toMatchObject({
      status: 403,
      code: 'insufficient_scope',
    });

    // Zakończenie sesji urządzenia w portalu unieważnia poświadczenie.
    const revoked = await http.request('DELETE', `/v1/me/sessions/${sessionId}`, {
      token: portal.accessToken,
    });
    expect(revoked.statusCode).toBe(204);
    const afterRevoke = await exchange({
      grant_type: 'refresh_token',
      refresh_token: credential,
      scope: 'sync',
    });
    expect(afterRevoke.statusCode).toBe(400);
    expect(afterRevoke.json()).toEqual({ error: 'invalid_grant' });
  });

  it('odrzuca błędne żądania wymiany zgodnie z RFC 6749', async () => {
    expect((await exchange({ grant_type: 'password', scope: 'sync' })).json()).toEqual({
      error: 'unsupported_grant_type',
    });
    expect((await exchange({ grant_type: 'refresh_token', scope: 'sync' })).json()).toEqual({
      error: 'invalid_request',
    });
    expect(
      (
        await exchange({ grant_type: 'refresh_token', refresh_token: 'x', scope: 'nieznany' })
      ).json(),
    ).toEqual({
      error: 'invalid_scope',
    });
    expect((await exchange({ grant_type: 'refresh_token', refresh_token: 'x' })).json()).toEqual({
      error: 'invalid_scope',
    });
    expect(
      (
        await exchange({ grant_type: 'refresh_token', refresh_token: 'nieznane', scope: 'sync' })
      ).json(),
    ).toEqual({
      error: 'invalid_grant',
    });
  });
});
