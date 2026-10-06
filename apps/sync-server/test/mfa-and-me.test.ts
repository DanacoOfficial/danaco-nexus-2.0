import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { startTestApp, type TestApp } from './app.js';
import {
  DEVICE,
  PASSWORD,
  client,
  login,
  registerVerified,
  totpFor,
  type Client,
} from './helpers.js';
import { SigningKeyService } from '../src/tokens/signing-keys.service.js';
import { TokenService } from '../src/tokens/token.service.js';
import { RateLimiter } from '../src/rate-limit/rate-limiter.js';

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

async function enableTotp(http: Client, accessToken: string) {
  const enroll = await http.request('POST', '/v1/me/totp', { token: accessToken });
  expect(enroll.statusCode).toBe(201);
  const { secret, otpauthUri } = enroll.json<{ secret: string; otpauthUri: string }>();
  expect(otpauthUri).toMatch(/^otpauth:\/\/totp\/Nexus%20One:/);
  const totp = totpFor(secret);
  const confirm = await http.request('POST', '/v1/me/totp/confirm', {
    token: accessToken,
    body: { code: await totp.generate() },
  });
  expect(confirm.statusCode).toBe(200);
  return { totp, recoveryCodes: confirm.json<{ recoveryCodes: string[] }>().recoveryCodes };
}

async function startLogin(http: Client, email: string) {
  const response = await http.request('POST', '/v1/auth/login', {
    body: { identifier: email, password: PASSWORD, device: DEVICE },
  });
  return response.json<{ mfaRequired: boolean; challengeId: string; methods: string[] }>();
}

describe('TOTP i kody zapasowe', () => {
  it('włącza TOTP, wymaga drugiego składnika i nie przyjmuje tego samego kodu dwa razy', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const { totp, recoveryCodes } = await enableTotp(http, tokens.accessToken);
    expect(recoveryCodes).toHaveLength(10);
    expect(recoveryCodes[0]).toMatch(/^[A-Z2-9]{5}-[A-Z2-9]{5}$/);
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).json().mfa).toEqual(
      { totp: true, passkeys: 0 },
    );

    const challenge = await startLogin(http, email);
    expect(challenge).toMatchObject({ mfaRequired: true, methods: ['totp', 'recovery'] });
    const wrong = await http.request('POST', '/v1/auth/mfa/totp', {
      body: { challengeId: challenge.challengeId, code: '000000' },
    });
    expect(wrong.json()).toMatchObject({ status: 401, code: 'invalid_mfa_code' });
    const letters = await http.request('POST', '/v1/auth/mfa/totp', {
      body: { challengeId: challenge.challengeId, code: 'abcdef' },
    });
    expect(letters.json()).toMatchObject({ code: 'invalid_mfa_code' });

    // Kod użyty przy potwierdzeniu jest z tego samego kroku czasu — ochrona przed powtórzeniem go odrzuca.
    const sameStep = await http.request('POST', '/v1/auth/mfa/totp', {
      body: { challengeId: challenge.challengeId, code: await totp.generate() },
    });
    expect(sameStep.json()).toMatchObject({ code: 'invalid_mfa_code' });
    const nextStep = await totp.generate({ epoch: Math.floor(Date.now() / 1000) + 30 });
    vi.useFakeTimers({ toFake: ['Date'], now: Date.now() + 30_000 });
    try {
      const ok = await http.request('POST', '/v1/auth/mfa/totp', {
        body: { challengeId: challenge.challengeId, code: nextStep },
      });
      expect(ok.statusCode).toBe(200);
      expect(ok.json().refreshToken).toBeTruthy();
      const second = await startLogin(http, email);
      const replay = await http.request('POST', '/v1/auth/mfa/totp', {
        body: { challengeId: second.challengeId, code: nextStep },
      });
      expect(replay.json()).toMatchObject({ code: 'invalid_mfa_code' });
      const consumed = await http.request('POST', '/v1/auth/mfa/totp', {
        body: { challengeId: challenge.challengeId, code: nextStep },
      });
      expect(consumed.json()).toMatchObject({ code: 'mfa_challenge_invalid' });
    } finally {
      vi.useRealTimers();
    }
  });

  it('loguje kodem zapasowym jednorazowo i unieważnia wyzwanie po 5 błędach', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const { recoveryCodes } = await enableTotp(http, tokens.accessToken);
    const code = String(recoveryCodes[0]);
    const first = await startLogin(http, email);
    const ok = await http.request('POST', '/v1/auth/mfa/recovery', {
      body: { challengeId: first.challengeId, code: code.toLowerCase() },
    });
    expect(ok.statusCode).toBe(200);
    const second = await startLogin(http, email);
    const reused = await http.request('POST', '/v1/auth/mfa/recovery', {
      body: { challengeId: second.challengeId, code },
    });
    expect(reused.json()).toMatchObject({ code: 'invalid_mfa_code' });
    for (let attempt = 0; attempt < 4; attempt += 1) {
      await http.request('POST', '/v1/auth/mfa/recovery', {
        body: { challengeId: second.challengeId, code: 'AAAAA-AAAAA' },
      });
    }
    const expired = await http.request('POST', '/v1/auth/mfa/recovery', {
      body: { challengeId: second.challengeId, code: String(recoveryCodes[1]) },
    });
    expect(expired.json()).toMatchObject({ code: 'mfa_challenge_invalid' });
  });

  it('regeneruje kody i wyłącza TOTP po potwierdzeniu hasłem, kończąc inne sesje', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const other = await login(http, email);
    const tokens = await login(http, email);
    const noTotp = await http.request('POST', '/v1/me/recovery-codes', {
      token: tokens.accessToken,
      body: { password: PASSWORD },
    });
    expect(noTotp.json()).toMatchObject({ status: 409, code: 'totp_not_enabled' });
    const { totp } = await enableTotp(http, tokens.accessToken);
    expect(
      (await http.request('POST', '/v1/me/totp', { token: tokens.accessToken })).json(),
    ).toMatchObject({ code: 'totp_already_enabled' });
    const again = await http.request('POST', '/v1/me/totp/confirm', {
      token: tokens.accessToken,
      body: { code: await totp.generate() },
    });
    expect(again.json()).toMatchObject({ code: 'totp_already_enabled' });
    const regenerated = await http.request('POST', '/v1/me/recovery-codes', {
      token: tokens.accessToken,
      body: { password: PASSWORD },
    });
    expect(regenerated.json().recoveryCodes).toHaveLength(10);
    const badPassword = await http.request('DELETE', '/v1/me/totp', {
      token: tokens.accessToken,
      body: { password: 'nie-to-haslo' },
    });
    expect(badPassword.json()).toMatchObject({ code: 'invalid_credentials' });
    expect(
      (
        await http.request('DELETE', '/v1/me/totp', {
          token: tokens.accessToken,
          body: { password: PASSWORD },
        })
      ).statusCode,
    ).toBe(204);
    expect((await http.request('GET', '/v1/me', { token: other.accessToken })).statusCode).toBe(
      401,
    );
    expect((await startLogin(http, email)).mfaRequired).toBe(false);
  });

  it('potwierdzenie bez rozpoczęcia włączania jest błędem', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const response = await http.request('POST', '/v1/me/totp/confirm', {
      token: tokens.accessToken,
      body: { code: '123456' },
    });
    expect(response.json()).toMatchObject({ status: 409, code: 'totp_not_enrolled' });
  });
});

describe('profil, hasło, sesje, urządzenia, zdarzenia', () => {
  it('zwraca i aktualizuje profil', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const profile = await http.request('GET', '/v1/me', { token: tokens.accessToken });
    expect(profile.json()).toMatchObject({
      email,
      emailVerified: true,
      displayName: 'Anna Test',
      plan: 'free',
      locale: 'pl',
      hasPassword: true,
      homeRegion: 'eu-central',
    });
    const username = `anna${Date.now()}`;
    const updated = await http.request('PATCH', '/v1/me', {
      token: tokens.accessToken,
      body: { displayName: 'Anna Nowak', username, locale: 'en' },
    });
    expect(updated.json()).toMatchObject({ displayName: 'Anna Nowak', username, locale: 'en' });
    const other = await login(http, await registerVerified(http));
    const conflict = await http.request('PATCH', '/v1/me', {
      token: other.accessToken,
      body: { username },
    });
    expect(conflict.json()).toMatchObject({ code: 'username_taken' });
    expect(
      (await http.request('PATCH', '/v1/me', { token: other.accessToken, body: {} })).statusCode,
    ).toBe(400);
  });

  it('zmienia hasło, kończąc pozostałe sesje, i odrzuca złe obecne hasło', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const other = await login(http, email);
    const tokens = await login(http, email);
    const wrong = await http.request('PUT', '/v1/me/password', {
      token: tokens.accessToken,
      body: { currentPassword: 'zle', newPassword: 'Nowe-Haslo-Bardzo-Dlugie' },
    });
    expect(wrong.json()).toMatchObject({ code: 'invalid_credentials' });
    const ok = await http.request('PUT', '/v1/me/password', {
      token: tokens.accessToken,
      body: { currentPassword: PASSWORD, newPassword: 'Nowe-Haslo-Bardzo-Dlugie' },
    });
    expect(ok.statusCode).toBe(204);
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).statusCode).toBe(
      200,
    );
    expect((await http.request('GET', '/v1/me', { token: other.accessToken })).statusCode).toBe(
      401,
    );
  });

  it('listuje i unieważnia sesje oraz zarządza urządzeniami', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const first = await login(http, email);
    const second = await login(http, email);
    const sessions = await http.request('GET', '/v1/me/sessions', { token: second.accessToken });
    const items = sessions.json<{
      items: { id: string; current: boolean; device: { id: string; name: string } }[];
    }>().items;
    expect(items).toHaveLength(2);
    expect(items.find((item) => item.current)?.id).toBe(second.sessionId);
    expect(items[0]?.device.name).toBe(DEVICE.name);
    expect(
      (
        await http.request('DELETE', `/v1/me/sessions/${first.sessionId}`, {
          token: second.accessToken,
        })
      ).statusCode,
    ).toBe(204);
    expect((await http.request('GET', '/v1/me', { token: first.accessToken })).statusCode).toBe(
      401,
    );
    const missing = await http.request('DELETE', `/v1/me/sessions/${first.sessionId}`, {
      token: second.accessToken,
    });
    expect(missing.json()).toMatchObject({ status: 404, code: 'session_not_found' });
    expect(
      (await http.request('DELETE', '/v1/me/sessions/nie-uuid', { token: second.accessToken }))
        .statusCode,
    ).toBe(400);

    const third = await login(http, email);
    expect(
      (
        await http.request('POST', '/v1/me/sessions/revoke-others', { token: second.accessToken })
      ).json(),
    ).toEqual({ revoked: 1 });
    expect((await http.request('GET', '/v1/me', { token: third.accessToken })).statusCode).toBe(
      401,
    );
    expect(
      (
        await http.request('POST', '/v1/me/sessions/revoke-others', { token: second.accessToken })
      ).json(),
    ).toEqual({ revoked: 0 });

    const devices = (
      await http.request('GET', '/v1/me/devices', { token: second.accessToken })
    ).json<{ items: { id: string }[] }>().items;
    expect(devices.length).toBeGreaterThanOrEqual(3);
    const [device] = devices;
    expect(
      (
        await http.request('PATCH', `/v1/me/devices/${device?.id}`, {
          token: second.accessToken,
          body: { name: 'Komputer w pracy' },
        })
      ).statusCode,
    ).toBe(204);
    const fourth = await login(http, email);
    const fourthDevice = (
      await http.request('GET', '/v1/me/sessions', { token: fourth.accessToken })
    )
      .json<{ items: { current: boolean; device: { id: string } }[] }>()
      .items.find((item) => item.current)?.device.id;
    expect(
      (
        await http.request('DELETE', `/v1/me/devices/${fourthDevice}`, {
          token: second.accessToken,
        })
      ).statusCode,
    ).toBe(204);
    expect((await http.request('GET', '/v1/me', { token: fourth.accessToken })).statusCode).toBe(
      401,
    );
    const unknownId = '0190f0f0-0000-7000-8000-000000000000';
    expect(
      (
        await http.request('PATCH', `/v1/me/devices/${unknownId}`, {
          token: second.accessToken,
          body: { name: 'x' },
        })
      ).json(),
    ).toMatchObject({ code: 'device_not_found' });
    expect(
      (
        await http.request('DELETE', `/v1/me/devices/${unknownId}`, { token: second.accessToken })
      ).json(),
    ).toMatchObject({ code: 'device_not_found' });
  });

  it('pokazuje zdarzenia bezpieczeństwa ze stronicowaniem', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: 'Zle-Haslo-2026!!', device: DEVICE },
    });
    const tokens = await login(http, email);
    const page = await http.request('GET', '/v1/me/security-events?limit=2', {
      token: tokens.accessToken,
    });
    const body = page.json<{
      items: { type: string; createdAt: string }[];
      nextBefore: string | null;
    }>();
    expect(body.items.map((item) => item.type)).toEqual(['login.succeeded', 'login.failed']);
    expect(body.nextBefore).toBe(body.items[1]?.createdAt);
    const rest = await http.request(
      'GET',
      `/v1/me/security-events?limit=10&before=${encodeURIComponent(String(body.nextBefore))}`,
      { token: tokens.accessToken },
    );
    expect(
      rest.json<{ items: { type: string }[]; nextBefore: null }>().items.map((item) => item.type),
    ).toEqual(['account.email_verified', 'account.registered']);
    expect(rest.json().nextBefore).toBeNull();
  });
});

describe('klucze podpisu i zakresy', () => {
  it('rotuje klucz, a tokeny podpisane starym kluczem pozostają ważne do jego wycofania', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const keys = testApp.app.get(SigningKeyService);
    // Weryfikacja przed rotacją buduje zbiór kluczy w pamięci podręcznej TokenService.
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).statusCode).toBe(
      200,
    );
    expect(await keys.rotateIfNeeded()).toBe(false);
    expect(await keys.rotateIfNeeded(new Date(Date.now() + 31 * 24 * 3600 * 1000))).toBe(true);
    keys.invalidate();
    const jwks = (await http.request('GET', '/.well-known/jwks.json')).json<{
      keys: { kid: string }[];
    }>();
    expect(jwks.keys).toHaveLength(2);
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).statusCode).toBe(
      200,
    );
    // Token podpisany nowym kluczem przechodzi — zbiór kluczy odświeża się po rotacji.
    const tokenService = testApp.app.get(TokenService);
    const fresh = await tokenService.issueAccessToken(
      await tokenService.verifyAccessToken(tokens.accessToken),
    );
    expect((await http.request('GET', '/v1/me', { token: fresh.token })).statusCode).toBe(200);
  });

  it('odrzuca token bez wymaganego zakresu (403)', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const claims = await testApp.app.get(TokenService).verifyAccessToken(tokens.accessToken);
    const limited = await testApp.app
      .get(TokenService)
      .issueAccessToken({ ...claims, scopes: ['sync'] });
    const response = await http.request('GET', '/v1/me', { token: limited.token });
    expect(response.json()).toMatchObject({ status: 403, code: 'insufficient_scope' });
    expect(
      (
        await testApp.app.get(TokenService).issueServiceToken(claims.userId, 'internal:avatars')
      ).split('.'),
    ).toHaveLength(3);
  });

  it('limiter można wyzerować dla podmiotu', async () => {
    const limiter = testApp.app.get(RateLimiter);
    const rule = { name: 'test', limit: 1, windowSeconds: 60 };
    await limiter.consume(rule, 'a');
    await expect(limiter.consume(rule, 'a')).rejects.toMatchObject({ code: 'rate_limited' });
    await limiter.reset(rule, 'a');
    await expect(limiter.consume(rule, 'a')).resolves.toBeUndefined();
  });
});
