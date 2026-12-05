// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/token-bridge.test.ts
// Responsibility:   Implements token-bridge.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startTestApp, type TestApp } from './app.js';

let testApp: TestApp;
let nexus: TestApp['nexus'];
beforeAll(async () => {
  testApp = await startTestApp();
  nexus = testApp.nexus;
});
afterAll(async () => {
  await testApp.close();
});

describe('warstwa zgodności tokenów Chromium', () => {
  const refresh = (token: string | undefined, grantType = 'refresh_token') =>
    testApp.app.inject({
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
    nexus.tokenCalls.length = 0;
    const [first, second, third] = await Promise.all([
      refresh('rodzina-a'),
      refresh('rodzina-a'),
      refresh('rodzina-a'),
    ]);
    expect(nexus.tokenCalls).toHaveLength(1);
    expect(Object.fromEntries(nexus.tokenCalls[0]?.body ?? [])).toEqual({
      grant_type: 'refresh_token',
      refresh_token: 'rodzina-a',
      client_id: 'nexus-one-desktop',
    });
    expect(nexus.tokenCalls[0]?.forwardedFor).toBe('203.0.113.7');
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
    expect(nexus.tokenCalls).toHaveLength(2);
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
    const empty = await testApp.app.inject({ method: 'POST', url: '/oauth2/v4/token' });
    expect(empty.json()).toMatchObject({ error: 'unsupported_grant_type' });
  });

  it('zgłasza niedostępność Nexusa jako błąd przejściowy', async () => {
    const offline = await testApp.startVariant({
      DANACO_NEXUS_2_TOKEN_URL: 'http://127.0.0.1:1/oauth/token',
    });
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
    nexus.tokenCalls.length = 0;
    nexus.revokeCalls.length = 0;
    await refresh('rodzina-b');
    const revoke = (payload?: string) =>
      testApp.app.inject({
        method: 'POST',
        url: '/o/oauth2/revoke',
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        ...(payload === undefined ? {} : { payload }),
      });
    const revoked = await revoke('token=rodzina-b');
    expect(revoked.statusCode).toBe(200);
    expect(revoked.json()).toEqual({});
    expect(Object.fromEntries(nexus.revokeCalls[0] ?? [])).toEqual({
      token: 'rodzina-b',
      token_type_hint: 'refresh_token',
      client_id: 'nexus-one-desktop',
    });
    // Odświeżenie unieważnionym tokenem trafia do Nexusa zamiast do zapamiętanego wyniku.
    await refresh('rodzina-b');
    expect(nexus.tokenCalls).toHaveLength(2);
    expect((await revoke('token=')).json()).toMatchObject({ error: 'invalid_request' });
    expect((await revoke()).statusCode).toBe(400);
    expect(nexus.revokeCalls).toHaveLength(1);
  });

  it('przekazuje profil konta z userinfo Nexusa', async () => {
    const ok = await testApp.app.inject({
      method: 'GET',
      url: '/oauth2/v1/userinfo',
      headers: { authorization: 'OAuth dostep-1' },
    });
    expect(ok.statusCode).toBe(200);
    expect(ok.json()).toEqual({ sub: 'konto', email: 'anna@nexus.test', name: 'Anna' });
    expect(
      (
        await testApp.app.inject({
          method: 'GET',
          url: '/oauth2/v1/userinfo',
          headers: { authorization: 'Bearer inny' },
        })
      ).statusCode,
    ).toBe(401);
    expect(
      (await testApp.app.inject({ method: 'GET', url: '/oauth2/v1/userinfo' })).statusCode,
    ).toBe(401);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
