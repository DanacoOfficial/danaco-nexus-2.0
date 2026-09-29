import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomUUID } from 'node:crypto';
import { startTestApp, type TestApp } from './app.js';
import { DEVICE, PASSWORD, client, login, registerVerified, type Client } from './helpers.js';
import { SoftAuthenticator } from './webauthn.js';

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

const authenticator = (userVerified = true) =>
  new SoftAuthenticator({ rpId: 'account.test', origin: 'https://account.test', userVerified });

async function enroll(http: Client, accessToken: string, key: SoftAuthenticator, name = 'Laptop') {
  const options = await http.request('POST', '/v1/me/passkeys/options', { token: accessToken });
  expect(options.statusCode).toBe(200);
  const body = options.json<{
    challenge: string;
    user: { id: string };
    authenticatorSelection: { residentKey: string; userVerification: string };
  }>();
  expect(body.authenticatorSelection).toMatchObject({
    residentKey: 'required',
    userVerification: 'required',
  });
  return http.request('POST', '/v1/me/passkeys', {
    token: accessToken,
    body: { name, response: key.create(body) },
  });
}

async function passwordless(http: Client, key: SoftAuthenticator, origin?: string) {
  const start = await http.request('POST', '/v1/auth/passkey/options');
  const { ceremonyId, options } = start.json<{
    ceremonyId: string;
    options: { challenge: string; allowCredentials?: unknown[] };
  }>();
  expect(options.allowCredentials ?? []).toEqual([]);
  return http.request('POST', '/v1/auth/passkey', {
    body: {
      ceremonyId,
      device: DEVICE,
      response: key.get(options, origin === undefined ? {} : { origin }),
    },
  });
}

describe('passkeys', () => {
  it('rejestruje klucz, loguje bez hasła i zarządza listą kluczy', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const key = authenticator();

    const created = await enroll(http, tokens.accessToken, key);
    expect(created.statusCode).toBe(201);
    const passkey = created.json<{ id: string; backupEligible: boolean; lastUsedAt: null }>();
    expect(passkey).toMatchObject({ backupEligible: true, lastUsedAt: null });

    const again = await enroll(http, tokens.accessToken, key);
    expect(again.json()).toMatchObject({ status: 409, code: 'passkey_exists' });

    const signedIn = await passwordless(http, key);
    expect(signedIn.statusCode).toBe(200);
    const session = signedIn.json<{ accessToken: string; refreshToken: string }>();
    expect(session.refreshToken).toBeDefined();
    const sessions = await http.request('GET', '/v1/me/sessions', { token: session.accessToken });
    expect(
      sessions
        .json<{ items: { current: boolean; authMethods: string[] }[] }>()
        .items.find((item) => item.current)?.authMethods,
    ).toEqual(['passkey']);

    const renamed = await http.request('PATCH', `/v1/me/passkeys/${passkey.id}`, {
      token: tokens.accessToken,
      body: { name: 'Klucz sprzętowy' },
    });
    expect(renamed.statusCode).toBe(204);
    const list = await http.request('GET', '/v1/me/passkeys', { token: tokens.accessToken });
    const items = list.json<{ items: { name: string; lastUsedAt: string | null }[] }>().items;
    expect(items).toHaveLength(1);
    expect(items[0]?.name).toBe('Klucz sprzętowy');
    expect(items[0]?.lastUsedAt).not.toBeNull();
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).json().mfa).toEqual(
      { totp: false, passkeys: 1 },
    );

    const missing = await http.request('PATCH', `/v1/me/passkeys/${randomUUID()}`, {
      token: tokens.accessToken,
      body: { name: 'x' },
    });
    expect(missing.json()).toMatchObject({ status: 404, code: 'passkey_not_found' });

    const wrongPassword = await http.request('DELETE', `/v1/me/passkeys/${passkey.id}`, {
      token: tokens.accessToken,
      body: { password: 'zle-haslo-1234' },
    });
    expect(wrongPassword.statusCode).toBe(401);
    const removed = await http.request('DELETE', `/v1/me/passkeys/${passkey.id}`, {
      token: tokens.accessToken,
      body: { password: PASSWORD },
    });
    expect(removed.statusCode).toBe(204);
    const removedAgain = await http.request('DELETE', `/v1/me/passkeys/${passkey.id}`, {
      token: tokens.accessToken,
      body: { password: PASSWORD },
    });
    expect(removedAgain.statusCode).toBe(404);
    expect((await passwordless(http, key)).json()).toMatchObject({ code: 'passkey_rejected' });

    const events = await http.request('GET', '/v1/me/security-events', {
      token: tokens.accessToken,
    });
    const types = events.json<{ items: { type: string }[] }>().items.map((item) => item.type);
    expect(types).toEqual(expect.arrayContaining(['passkey.registered', 'passkey.removed']));
  });

  it('wymaga passkey jako drugiego składnika po haśle', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const key = authenticator();
    expect((await enroll(http, tokens.accessToken, key)).statusCode).toBe(201);

    const first = await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: PASSWORD, device: DEVICE },
    });
    const challenge = first.json<{
      mfaRequired: boolean;
      challengeId: string;
      methods: string[];
    }>();
    expect(challenge).toMatchObject({ mfaRequired: true, methods: ['passkey'] });

    const noOptions = await http.request('POST', '/v1/auth/mfa/passkey', {
      body: { challengeId: challenge.challengeId, response: key.get({ challenge: 'AAAA' }) },
    });
    expect(noOptions.json()).toMatchObject({ code: 'webauthn_ceremony_expired' });

    const options = await http.request('POST', '/v1/auth/mfa/passkey/options', {
      body: { challengeId: challenge.challengeId },
    });
    const requestOptions = options.json<{
      challenge: string;
      allowCredentials: { id: string }[];
    }>();
    expect(requestOptions.allowCredentials.map((credential) => credential.id)).toEqual([key.id]);

    const otherKey = authenticator();
    const foreign = await http.request('POST', '/v1/auth/mfa/passkey', {
      body: { challengeId: challenge.challengeId, response: otherKey.get(requestOptions) },
    });
    expect(foreign.json()).toMatchObject({ status: 401, code: 'passkey_rejected' });

    const done = await http.request('POST', '/v1/auth/mfa/passkey', {
      body: { challengeId: challenge.challengeId, response: key.get(requestOptions) },
    });
    expect(done.statusCode).toBe(200);
    const replay = await http.request('POST', '/v1/auth/mfa/passkey', {
      body: { challengeId: challenge.challengeId, response: key.get(requestOptions) },
    });
    expect(replay.json()).toMatchObject({ code: 'mfa_challenge_invalid' });
  });

  it('odrzuca obcy origin, brak weryfikacji użytkownika, cofnięty licznik i wygasłą ceremonię', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);

    const noUv = authenticator(false);
    expect((await enroll(http, tokens.accessToken, noUv)).json()).toMatchObject({
      code: 'passkey_rejected',
    });
    const expired = await http.request('POST', '/v1/me/passkeys', {
      token: tokens.accessToken,
      body: {
        name: 'x',
        response: authenticator().create({ challenge: 'AAAA', user: { id: 'AA' } }),
      },
    });
    expect(expired.json()).toMatchObject({ code: 'webauthn_ceremony_expired' });

    const key = authenticator();
    expect((await enroll(http, tokens.accessToken, key)).statusCode).toBe(201);
    expect((await passwordless(http, key, 'https://evil.test')).json()).toMatchObject({
      code: 'passkey_rejected',
    });
    expect((await passwordless(http, key)).statusCode).toBe(200);

    // Sklonowany klucz: licznik nie rośnie względem zapisanego.
    const start = await http.request('POST', '/v1/auth/passkey/options');
    const { ceremonyId, options } = start.json<{
      ceremonyId: string;
      options: { challenge: string };
    }>();
    const cloned = await http.request('POST', '/v1/auth/passkey', {
      body: { ceremonyId, device: DEVICE, response: key.get(options, { counter: 1 }) },
    });
    expect(cloned.json()).toMatchObject({ code: 'passkey_rejected' });
    const reused = await http.request('POST', '/v1/auth/passkey', {
      body: { ceremonyId, device: DEVICE, response: key.get(options) },
    });
    expect(reused.json()).toMatchObject({ code: 'webauthn_ceremony_expired' });
  });

  it('nie wydaje opcji MFA passkey dla wyzwania bez tej metody', async () => {
    const http = client(testApp.app);
    const response = await http.request('POST', '/v1/auth/mfa/passkey/options', {
      body: { challengeId: 'nieistniejace-wyzwanie' },
    });
    expect(response.json()).toMatchObject({ code: 'mfa_challenge_invalid' });
  });
});
