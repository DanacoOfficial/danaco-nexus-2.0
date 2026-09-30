import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { generateKeyPairSync } from 'node:crypto';
import { startTestApp, testConfig, type TestApp } from './app.js';
import {
  DEVICE,
  client,
  login,
  registerVerified,
  totpFor,
  uniqueEmail,
  type Client,
} from './helpers.js';
import { lastMailTo, tokenFromLink } from './mail.js';
import { TestIdp, type IdpUser } from './oauth-idp.js';
import { createOAuthProviders } from '../src/oauth/providers.js';
import { loadConfig } from '../src/config/config.js';

const idp = new TestIdp();
let testApp: TestApp;

beforeAll(async () => {
  await idp.start();
  testApp = await startTestApp({
    OAUTH_ALLOW_INSECURE_ISSUERS: 'true',
    OAUTH_GOOGLE_CLIENT_ID: idp.clientId,
    OAUTH_GOOGLE_CLIENT_SECRET: idp.clientSecret,
    OAUTH_GOOGLE_ISSUER: idp.url,
    OAUTH_GITHUB_CLIENT_ID: idp.clientId,
    OAUTH_GITHUB_CLIENT_SECRET: idp.clientSecret,
    OAUTH_GITHUB_WEB_URL: idp.url,
    OAUTH_GITHUB_API_URL: idp.url,
  });
});
afterAll(async () => {
  await testApp.close();
  await idp.stop();
});

let subject = 1000;
const nextSubject = () => String((subject += 1));

/** Pełny przebieg: start → strona dostawcy (symulowana) → powrót → portal z kodem. */
async function signIn(http: Client, provider: string, user: IdpUser, tamperState = false) {
  const start = await http.request('GET', `/v1/auth/oauth/${provider}/start`);
  expect(start.statusCode).toBe(302);
  const location = String(start.headers.location);
  const { code, state } = idp.authorize(location, user);
  const callback = await http.request(
    'GET',
    `/v1/auth/oauth/${provider}/callback?code=${code}&state=${tamperState ? 'x' + state : state}`,
  );
  expect(callback.statusCode).toBe(302);
  const target = new URL(String(callback.headers.location));
  expect(target.origin + target.pathname).toBe('https://account.test/oauth/complete');
  return { authorizationUrl: new URL(location), result: new URLSearchParams(target.hash.slice(1)) };
}

async function exchange(http: Client, code: string) {
  return http.request('POST', '/v1/auth/oauth/exchange', { body: { code, device: DEVICE } });
}

describe('logowanie kontem zewnętrznym', () => {
  it('listuje włączonych dostawców i odrzuca wyłączonego', async () => {
    const http = client(testApp.app);
    const providers = await http.request('GET', '/v1/auth/oauth/providers');
    expect(providers.json()).toEqual({ providers: ['google', 'github'] });
    const disabled = await http.request('GET', '/v1/auth/oauth/apple/start');
    expect(disabled.json()).toMatchObject({ status: 404, code: 'oauth_provider_disabled' });
    const unknown = await http.request('GET', '/v1/auth/oauth/facebook/start');
    expect(unknown.statusCode).toBe(400);
  });

  it('OIDC: zakłada konto, loguje ponownie tą samą tożsamością i jednorazowo wymienia kod', async () => {
    const http = client(testApp.app);
    const email = uniqueEmail('google');
    const user = { sub: nextSubject(), email, email_verified: true, name: 'Ola Google' };
    const { authorizationUrl, result } = await signIn(http, 'google', user);
    expect(authorizationUrl.searchParams.get('code_challenge_method')).toBe('S256');
    expect(authorizationUrl.searchParams.get('scope')).toBe('openid email profile');
    expect(authorizationUrl.searchParams.get('redirect_uri')).toBe(
      'https://account.test/v1/auth/oauth/google/callback',
    );
    const code = result.get('code') ?? '';
    const first = await exchange(http, code);
    expect(first.statusCode).toBe(200);
    const tokens = first.json<{ mfaRequired: false; tokens: { accessToken: string } }>().tokens;
    const profile = await http.request('GET', '/v1/me', { token: tokens.accessToken });
    expect(profile.json()).toMatchObject({
      email,
      displayName: 'Ola Google',
      emailVerified: true,
      hasPassword: false,
    });
    expect((await exchange(http, code)).json()).toMatchObject({ code: 'oauth_failed' });

    const again = await signIn(http, 'google', { ...user, email: 'zmieniony@nexus.test' });
    const second = await exchange(http, again.result.get('code') ?? '');
    const secondTokens = second.json<{ tokens: { accessToken: string } }>().tokens;
    expect(
      (await http.request('GET', '/v1/me', { token: secondTokens.accessToken })).json().id,
    ).toBe(profile.json().id);
  });

  it('łączy z istniejącym kontem tylko potwierdzony adres i wymaga MFA konta', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const unverified = await signIn(http, 'google', {
      sub: nextSubject(),
      email,
      email_verified: false,
    });
    expect(unverified.result.get('error')).toBe('oauth_link_required');

    const tokens = await login(http, email);
    const enroll = await http.request('POST', '/v1/me/totp', { token: tokens.accessToken });
    expect(enroll.statusCode).toBe(201);
    const totp = totpFor(enroll.json<{ secret: string }>().secret);
    await http.request('POST', '/v1/me/totp/confirm', {
      token: tokens.accessToken,
      body: { code: await totp.generate() },
    });

    const linked = await signIn(http, 'google', {
      sub: nextSubject(),
      email: email.toUpperCase(),
      email_verified: 'true',
    });
    const outcome = await exchange(http, linked.result.get('code') ?? '');
    expect(outcome.json()).toMatchObject({ mfaRequired: true, methods: ['totp', 'recovery'] });
    const events = await http.request('GET', '/v1/me/security-events', {
      token: tokens.accessToken,
    });
    expect(events.json<{ items: { type: string }[] }>().items.map((item) => item.type)).toContain(
      'sso.linked',
    );
  });

  it('konto z niepotwierdzonym adresem wymaga potwierdzenia linkiem Nexus', async () => {
    const http = client(testApp.app);
    const email = uniqueEmail('unverified');
    const { result } = await signIn(http, 'google', {
      sub: nextSubject(),
      email,
      email_verified: false,
    });
    const blocked = await exchange(http, result.get('code') ?? '');
    expect(blocked.json()).toMatchObject({ status: 403, code: 'email_not_verified' });
    const token = tokenFromLink((await lastMailTo(email)).text);
    expect(
      (await http.request('POST', '/v1/auth/verify-email', { body: { token } })).statusCode,
    ).toBe(204);
  });

  it('GitHub: główny potwierdzony adres z API i obsługa błędów', async () => {
    const http = client(testApp.app);
    const email = uniqueEmail('github');
    const { authorizationUrl, result } = await signIn(http, 'github', {
      sub: nextSubject(),
      email,
      email_verified: true,
    });
    expect(authorizationUrl.pathname).toBe('/login/oauth/authorize');
    const signedIn = await exchange(http, result.get('code') ?? '');
    const tokens = signedIn.json<{ tokens: { accessToken: string } }>().tokens;
    expect(
      (await http.request('GET', '/v1/me', { token: tokens.accessToken })).json(),
    ).toMatchObject({
      email,
      displayName: 'octo',
    });

    const noEmail = await signIn(http, 'github', { sub: nextSubject() });
    expect(noEmail.result.get('error')).toBe('oauth_email_missing');
    idp.failUserApi = true;
    const apiDown = await signIn(http, 'github', { sub: nextSubject(), email: uniqueEmail() });
    idp.failUserApi = false;
    expect(apiDown.result.get('error')).toBe('oauth_failed');
  });

  it('odrzuca podmieniony state, obcy kod i powrót formularzem bez state', async () => {
    const http = client(testApp.app);
    const tampered = await signIn(
      http,
      'google',
      { sub: nextSubject(), email: uniqueEmail() },
      true,
    );
    expect(tampered.result.get('error')).toBe('oauth_failed');

    const start = await http.request('GET', '/v1/auth/oauth/google/start');
    const state = new URL(String(start.headers.location)).searchParams.get('state') ?? '';
    const badCode = await http.request(
      'GET',
      `/v1/auth/oauth/google/callback?code=nieznany&state=${state}`,
    );
    expect(new URL(String(badCode.headers.location)).hash).toBe('#error=oauth_failed');

    // Stan wydany dla Google nie zadziała w powrocie GitHub.
    const googleStart = await http.request('GET', '/v1/auth/oauth/google/start');
    const googleState = new URL(String(googleStart.headers.location)).searchParams.get('state');
    const crossed = await http.request(
      'GET',
      `/v1/auth/oauth/github/callback?code=x&state=${googleState ?? ''}`,
    );
    expect(new URL(String(crossed.headers.location)).hash).toBe('#error=oauth_failed');

    const form = await testApp.app.inject({
      method: 'POST',
      url: '/v1/auth/oauth/google/callback',
      headers: { 'content-type': 'application/x-www-form-urlencoded' },
      payload: 'code=abc',
    });
    expect(form.statusCode).toBe(303);
    expect(new URL(String(form.headers.location)).hash).toBe('#error=oauth_failed');
  });
});

describe('konfiguracja dostawców', () => {
  it('włącza Apple i Microsoft tylko z kompletem zmiennych', () => {
    const { privateKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' });
    const pem = privateKey.export({ format: 'pem', type: 'pkcs8' }).toString();
    const providers = createOAuthProviders(
      testConfig({
        OAUTH_APPLE_CLIENT_ID: 'pl.nexus.web',
        OAUTH_APPLE_TEAM_ID: 'TEAM123456',
        OAUTH_APPLE_KEY_ID: 'KEY1234567',
        OAUTH_APPLE_PRIVATE_KEY: pem,
        OAUTH_MICROSOFT_CLIENT_ID: 'ms-client',
        OAUTH_MICROSOFT_CLIENT_SECRET: 'ms-secret',
        OAUTH_GITHUB_CLIENT_ID: 'gh',
      }),
    );
    expect([...providers.keys()]).toEqual(['microsoft', 'apple']);
  });

  it('nie dopuszcza IdP po HTTP w produkcji', () => {
    expect(() =>
      loadConfig({
        ...Object.fromEntries(
          Object.entries(testConfig()).filter(([, value]) => typeof value === 'string'),
        ),
        NEXUS_DATA_ENCRYPTION_KEYS: `k1:${Buffer.alloc(32, 7).toString('base64')}`,
        WEBAUTHN_ORIGINS: 'https://account.test',
        NODE_ENV: 'production',
        OAUTH_ALLOW_INSECURE_ISSUERS: 'true',
      }),
    ).toThrow('niedozwolone w produkcji');
  });
});
