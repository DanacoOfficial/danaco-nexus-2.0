import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { eq } from 'drizzle-orm';
import { startTestApp, type TestApp } from './app.js';
import { DEVICE, client, login, registerVerified } from './helpers.js';
import { SoftAuthenticator } from './webauthn.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { users } from '../src/database/schema.js';

// Biblioteka zwraca `verified: false` bez wyjątku dla części niezgodności — usługa musi to odrzucić.
const verification = vi.hoisted(() => ({ forceUnverified: false }));
vi.mock('@simplewebauthn/server', async (importOriginal) => {
  const original = await importOriginal<typeof import('@simplewebauthn/server')>();
  return {
    ...original,
    verifyRegistrationResponse: async (
      ...args: Parameters<typeof original.verifyRegistrationResponse>
    ) =>
      verification.forceUnverified
        ? { verified: false }
        : original.verifyRegistrationResponse(...args),
    verifyAuthenticationResponse: async (
      ...args: Parameters<typeof original.verifyAuthenticationResponse>
    ) => {
      const result = await original.verifyAuthenticationResponse(...args);
      return verification.forceUnverified ? { ...result, verified: false } : result;
    },
  };
});

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

const key = () => new SoftAuthenticator({ rpId: 'account.test', origin: 'https://account.test' });

describe('passkeys — przypadki brzegowe', () => {
  it('rejestracja bez listy transportów, odrzucenie niezweryfikowanej odpowiedzi i konta wyłączonego', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const authenticator = key();

    const enroll = async () => {
      const options = await http.request('POST', '/v1/me/passkeys/options', {
        token: tokens.accessToken,
      });
      const response = authenticator.create(options.json());
      const withoutTransports = {
        clientDataJSON: response.response.clientDataJSON,
        attestationObject: response.response.attestationObject,
      };
      return http.request('POST', '/v1/me/passkeys', {
        token: tokens.accessToken,
        body: { name: 'Bez transportów', response: { ...response, response: withoutTransports } },
      });
    };
    verification.forceUnverified = true;
    expect((await enroll()).json()).toMatchObject({ code: 'passkey_rejected' });
    verification.forceUnverified = false;
    expect((await enroll()).statusCode).toBe(201);

    const passwordless = async () => {
      const start = await http.request('POST', '/v1/auth/passkey/options');
      const { ceremonyId, options } = start.json<{
        ceremonyId: string;
        options: { challenge: string };
      }>();
      return http.request('POST', '/v1/auth/passkey', {
        body: { ceremonyId, device: DEVICE, response: authenticator.get(options) },
      });
    };
    verification.forceUnverified = true;
    expect((await passwordless()).json()).toMatchObject({ code: 'passkey_rejected' });
    verification.forceUnverified = false;

    const db = testApp.app.get<Database>(DATABASE);
    await db.update(users).set({ status: 'locked' }).where(eq(users.email, email));
    expect((await passwordless()).json()).toMatchObject({ code: 'passkey_rejected' });
  });
});
