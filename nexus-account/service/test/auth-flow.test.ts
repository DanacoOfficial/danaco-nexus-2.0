import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startTestApp, type TestApp } from './app.js';
import { lastMailTo, mailCount, tokenFromLink } from './mail.js';
import {
  DEVICE,
  PASSWORD,
  client,
  clientIp,
  login,
  registerVerified,
  uniqueEmail,
} from './helpers.js';

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

describe('rejestracja i weryfikacja e-mail', () => {
  it('rejestruje konto, wysyła link i blokuje logowanie do czasu weryfikacji', async () => {
    const http = client(testApp.app);
    const email = uniqueEmail();
    const registered = await http.request('POST', '/v1/auth/register', {
      body: {
        email,
        password: PASSWORD,
        displayName: 'Jan',
        username: `jan${Date.now()}`,
        locale: 'en',
      },
    });
    expect(registered.statusCode).toBe(202);
    const mail = await lastMailTo(email);
    expect(mail.subject).toBe('Confirm your email — Nexus One');
    const early = await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: PASSWORD, device: DEVICE },
    });
    expect(early.statusCode).toBe(403);
    expect(early.json()).toMatchObject({ code: 'email_not_verified' });
    const token = tokenFromLink(mail.text);
    expect(
      (await http.request('POST', '/v1/auth/verify-email', { body: { token } })).statusCode,
    ).toBe(204);
    const reused = await http.request('POST', '/v1/auth/verify-email', { body: { token } });
    expect(reused.json()).toMatchObject({ status: 400, code: 'invalid_email_token' });
    const tokens = await login(http, email);
    expect(tokens.refreshToken).toHaveLength(43);
  });

  it('nie ujawnia istnienia adresu i wysyła właścicielowi link resetu', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const before = await mailCount(email);
    const again = await http.request('POST', '/v1/auth/register', {
      body: { email, password: PASSWORD, displayName: 'Ktoś' },
    });
    expect(again.statusCode).toBe(202);
    await expect.poll(() => mailCount(email)).toBe(before + 1);
    expect((await lastMailTo(email)).subject).toBe('Reset hasła — Nexus One');
  });

  it('odrzuca zajętą nazwę użytkownika i niepoprawne dane', async () => {
    const http = client(testApp.app);
    const username = `ola${Date.now()}`;
    await http.request('POST', '/v1/auth/register', {
      body: { email: uniqueEmail(), password: PASSWORD, displayName: 'Ola', username },
    });
    const taken = await http.request('POST', '/v1/auth/register', {
      body: { email: uniqueEmail(), password: PASSWORD, displayName: 'Ola', username },
    });
    expect(taken.json()).toMatchObject({ status: 409, code: 'username_taken' });
    const invalid = await http.request('POST', '/v1/auth/register', {
      body: { email: 'zly', password: 'krotkie', displayName: '' },
    });
    expect(invalid.statusCode).toBe(400);
    expect(invalid.headers['content-type']).toContain('application/problem+json');
    expect(invalid.json()).toMatchObject({ code: 'validation_failed' });
    expect(invalid.json().errors.length).toBeGreaterThanOrEqual(3);
  });

  it('ponownie wysyła link weryfikacyjny tylko dla niezweryfikowanych kont', async () => {
    const http = client(testApp.app);
    const email = uniqueEmail();
    await http.request('POST', '/v1/auth/register', {
      body: { email, password: PASSWORD, displayName: 'X' },
    });
    await expect.poll(() => mailCount(email)).toBe(1);
    expect(
      (await http.request('POST', '/v1/auth/verify-email/resend', { body: { email } })).statusCode,
    ).toBe(202);
    await expect.poll(() => mailCount(email)).toBe(2);
    await http.request('POST', '/v1/auth/verify-email', {
      body: { token: tokenFromLink((await lastMailTo(email)).text) },
    });
    await http.request('POST', '/v1/auth/verify-email/resend', { body: { email } });
    await http.request('POST', '/v1/auth/verify-email/resend', { body: { email: uniqueEmail() } });
    expect(await mailCount(email)).toBe(2);
  });
});

describe('logowanie', () => {
  it('loguje nazwą użytkownika i odrzuca złe hasło lub nieznane konto', async () => {
    const http = client(testApp.app);
    const username = `kuba${Date.now()}`;
    const email = uniqueEmail();
    await http.request('POST', '/v1/auth/register', {
      body: { email, password: PASSWORD, displayName: 'Kuba', username },
    });
    await http.request('POST', '/v1/auth/verify-email', {
      body: { token: tokenFromLink((await lastMailTo(email)).text) },
    });
    expect((await login(http, username)).accessToken.split('.')).toHaveLength(3);
    const wrong = await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: 'Zle-Haslo-2026!!', device: DEVICE },
    });
    expect(wrong.json()).toMatchObject({ status: 401, code: 'invalid_credentials' });
    const unknown = await http.request('POST', '/v1/auth/login', {
      body: { identifier: uniqueEmail(), password: PASSWORD, device: DEVICE },
    });
    expect(unknown.json()).toMatchObject({ status: 401, code: 'invalid_credentials' });
  });

  it('blokuje konto na 15 minut po 10 nieudanych próbach', async () => {
    const email = await registerVerified(client(testApp.app));
    for (let attempt = 0; attempt < 10; attempt += 1) {
      const response = await client(testApp.app).request('POST', '/v1/auth/login', {
        body: { identifier: email, password: `Zle-Haslo-nr-${attempt}`, device: DEVICE },
      });
      expect(response.statusCode).toBe(401);
    }
    const locked = await client(testApp.app).request('POST', '/v1/auth/login', {
      body: { identifier: email, password: PASSWORD, device: DEVICE },
    });
    expect(locked.statusCode).toBe(423);
    expect(locked.json().retryAfter).toBeGreaterThan(800);
  });

  it('ogranicza liczbę prób z jednego adresu IP (429 z retryAfter)', async () => {
    const http = client(testApp.app, clientIp());
    let last = 0;
    for (let attempt = 0; attempt < 11; attempt += 1) {
      last = (
        await http.request('POST', '/v1/auth/login', {
          body: { identifier: uniqueEmail(), password: 'x', device: DEVICE },
        })
      ).statusCode;
    }
    expect(last).toBe(429);
  });
});

describe('tokeny i sesje', () => {
  it('rotuje refresh token i wykrywa ponowne użycie, unieważniając sesję', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const rotated = await http.request('POST', '/v1/auth/token/refresh', {
      body: { refreshToken: tokens.refreshToken },
    });
    expect(rotated.statusCode).toBe(200);
    const next = rotated.json<{ refreshToken: string; accessToken: string }>();
    expect(next.refreshToken).not.toBe(tokens.refreshToken);
    expect((await http.request('GET', '/v1/me', { token: next.accessToken })).statusCode).toBe(200);
    const reuse = await http.request('POST', '/v1/auth/token/refresh', {
      body: { refreshToken: tokens.refreshToken },
    });
    expect(reuse.json()).toMatchObject({ status: 401, code: 'refresh_token_reused' });
    expect((await http.request('GET', '/v1/me', { token: next.accessToken })).json()).toMatchObject(
      { code: 'invalid_token' },
    );
    const afterRevoke = await http.request('POST', '/v1/auth/token/refresh', {
      body: { refreshToken: next.refreshToken },
    });
    expect(afterRevoke.json()).toMatchObject({ code: 'invalid_refresh_token' });
    expect(
      (await http.request('POST', '/v1/auth/token/refresh', { body: {} })).json(),
    ).toMatchObject({ code: 'invalid_refresh_token' });
  });

  it('w trybie portalu trzyma refresh token w ciasteczku HttpOnly i wymaga CSRF', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const portal = { 'x-nexus-client': 'portal' };
    const response = await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: PASSWORD, device: { ...DEVICE, platform: 'web' } },
      headers: portal,
    });
    expect(response.json().tokens.refreshToken).toBeUndefined();
    const cookies = Object.fromEntries(response.cookies.map((cookie) => [cookie.name, cookie]));
    const refreshCookie = cookies['__Host-nexus_refresh'];
    const csrfCookie = cookies['__Host-nexus_csrf'];
    expect(refreshCookie).toMatchObject({
      httpOnly: true,
      secure: true,
      sameSite: 'Strict',
      path: '/',
    });
    expect(csrfCookie?.httpOnly).toBeFalsy();
    const jar = {
      '__Host-nexus_refresh': String(refreshCookie?.value),
      '__Host-nexus_csrf': String(csrfCookie?.value),
    };
    const noCsrf = await http.request('POST', '/v1/auth/token/refresh', {
      body: {},
      headers: portal,
      cookies: jar,
    });
    expect(noCsrf.json()).toMatchObject({ status: 403, code: 'csrf_failed' });
    const ok = await http.request('POST', '/v1/auth/token/refresh', {
      body: {},
      headers: { ...portal, 'x-csrf-token': String(csrfCookie?.value) },
      cookies: jar,
    });
    expect(ok.statusCode).toBe(200);
    const rotatedCookie = ok.cookies.find((cookie) => cookie.name === '__Host-nexus_refresh');
    const logout = await http.request('POST', '/v1/auth/logout', {
      body: {},
      headers: { ...portal, 'x-csrf-token': String(csrfCookie?.value) },
      cookies: { ...jar, '__Host-nexus_refresh': String(rotatedCookie?.value) },
    });
    expect(logout.statusCode).toBe(204);
    expect(logout.cookies.find((cookie) => cookie.name === '__Host-nexus_refresh')?.value).toBe('');
  });

  it('wylogowanie kończy sesję; nieznany token wylogowania jest ignorowany', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    expect(
      (
        await http.request('POST', '/v1/auth/logout', {
          body: { refreshToken: tokens.refreshToken },
        })
      ).statusCode,
    ).toBe(204);
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).statusCode).toBe(
      401,
    );
    expect(
      (await http.request('POST', '/v1/auth/logout', { body: { refreshToken: 'x'.repeat(43) } }))
        .statusCode,
    ).toBe(204);
  });

  it('odrzuca brak tokenu, zły schemat nagłówka i sfałszowany podpis', async () => {
    const http = client(testApp.app);
    expect((await http.request('GET', '/v1/me')).json()).toMatchObject({
      status: 401,
      code: 'invalid_token',
    });
    expect(
      (await http.request('GET', '/v1/me', { headers: { authorization: 'Basic abc' } })).statusCode,
    ).toBe(401);
    const tokens = await login(http, await registerVerified(http));
    const [header, payload] = tokens.accessToken.split('.');
    expect(
      (await http.request('GET', '/v1/me', { token: `${header}.${payload}.AAAA` })).statusCode,
    ).toBe(401);
  });
});

describe('reset hasła', () => {
  it('ustawia nowe hasło linkiem z e-maila i kończy wszystkie sesje', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    expect(
      (await http.request('POST', '/v1/auth/password/forgot', { body: { email } })).statusCode,
    ).toBe(202);
    const token = tokenFromLink((await lastMailTo(email)).text);
    const reset = await http.request('POST', '/v1/auth/password/reset', {
      body: { token, password: 'Nowe-Haslo-Bardzo-Dlugie' },
    });
    expect(reset.statusCode).toBe(204);
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).statusCode).toBe(
      401,
    );
    expect((await login(http, email, 'Nowe-Haslo-Bardzo-Dlugie')).accessToken).toBeTruthy();
    expect(
      (await http.request('POST', '/v1/auth/password/forgot', { body: { email: uniqueEmail() } }))
        .statusCode,
    ).toBe(202);
  });

  it('limituje wysyłkę e-maili dla jednego adresu', async () => {
    const email = uniqueEmail();
    let status = 0;
    for (let attempt = 0; attempt < 4; attempt += 1) {
      status = (
        await client(testApp.app).request('POST', '/v1/auth/password/forgot', { body: { email } })
      ).statusCode;
    }
    expect(status).toBe(429);
  });
});

describe('discovery', () => {
  it('publikuje JWKS i konfigurację', async () => {
    const http = client(testApp.app);
    await login(http, await registerVerified(http));
    const jwks = await http.request('GET', '/.well-known/jwks.json');
    expect(jwks.headers['cache-control']).toBe('public, max-age=300');
    expect(jwks.json().keys[0]).toMatchObject({
      kty: 'EC',
      crv: 'P-256',
      alg: 'ES256',
      use: 'sig',
    });
    expect(jwks.json().keys[0]).not.toHaveProperty('d');
    const discovery = await http.request('GET', '/.well-known/nexus-configuration');
    expect(discovery.json()).toEqual({
      issuer: 'https://account.test',
      jwks_uri: 'https://account.test/.well-known/jwks.json',
      audience: 'nexus',
      region: 'eu-central',
    });
  });
});
