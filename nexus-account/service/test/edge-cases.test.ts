import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { generateKeyPairSync, randomBytes, randomUUID } from 'node:crypto';
import argon2 from 'argon2';
import { eq } from 'drizzle-orm';
import { Reflector } from '@nestjs/core';
import type { ExecutionContext } from '@nestjs/common';
import { startTestApp, testConfig, TEST_KEY, type TestApp } from './app.js';
import {
  DEVICE,
  PASSWORD,
  client,
  login,
  registerVerified,
  totpFor,
  uniqueEmail,
  type Client,
} from './helpers.js';
import { TestIdp } from './oauth-idp.js';
import {
  IDP_CERT,
  IDP_ENTRY_POINT,
  IDP_ISSUER,
  readAuthnRequest,
  samlResponse,
} from './saml-idp.js';
import { FieldCipher } from '../src/common/crypto.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { subscriptions, users } from '../src/database/schema.js';
import { REDIS } from '../src/redis/redis.module.js';
import { OAuthService } from '../src/oauth/oauth.service.js';
import { appleClientSecret, createOAuthProviders } from '../src/oauth/providers.js';
import { DnsTxtResolver } from '../src/organizations/organizations.service.js';
import { PrivacyService } from '../src/privacy/privacy.service.js';
import { BillingService } from '../src/subscriptions/billing.service.js';
import { AuthGuard } from '../src/tokens/auth.guard.js';
import { TokenService } from '../src/tokens/token.service.js';

const idp = new TestIdp();
let testApp: TestApp;
let db: Database;
let applePem = '';

beforeAll(async () => {
  await idp.start();
  applePem = generateKeyPairSync('ec', { namedCurve: 'P-256' })
    .privateKey.export({ format: 'pem', type: 'pkcs8' })
    .toString();
  testApp = await startTestApp({
    OAUTH_ALLOW_INSECURE_ISSUERS: 'true',
    OAUTH_APPLE_CLIENT_ID: idp.clientId,
    OAUTH_APPLE_TEAM_ID: 'TEAM123456',
    OAUTH_APPLE_KEY_ID: 'KEY1234567',
    OAUTH_APPLE_PRIVATE_KEY: applePem,
    OAUTH_APPLE_ISSUER: idp.url,
  });
  db = testApp.app.get(DATABASE);
});
afterAll(async () => {
  await testApp.close();
  await idp.stop();
});

const userIdOf = async (http: Client, token: string) =>
  (await http.request('GET', '/v1/me', { token })).json<{ id: string }>().id;

describe('kryptografia pól', () => {
  it('odrzuca kopertę bez identyfikatora klucza', () => {
    const cipher = new FieldCipher([{ id: 'k1', key: Buffer.from(TEST_KEY, 'base64') }]);
    expect(() => cipher.decrypt(Buffer.from([1]), 'x')).toThrow('Brak klucza szyfrowania');
    expect(cipher.keyIdOf(Buffer.from([1]))).toBe('');
  });
});

describe('logowanie i sesje — przypadki brzegowe', () => {
  it('konto wyłączone, przestarzały hash hasła, nieznany refresh token i sesja bez metadanych', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);

    // Hash z parametrami słabszymi niż bieżące — po udanym logowaniu zostaje przeliczony.
    const weak = await argon2.hash(PASSWORD, {
      type: argon2.argon2id,
      memoryCost: 4096,
      timeCost: 3,
    });
    await db.update(users).set({ passwordHash: weak }).where(eq(users.email, email));
    await login(http, email);
    const [rehashed] = await db
      .select({ hash: users.passwordHash })
      .from(users)
      .where(eq(users.email, email));
    expect(rehashed?.hash).not.toBe(weak);

    await db.update(users).set({ status: 'locked' }).where(eq(users.email, email));
    const disabled = await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: PASSWORD, device: DEVICE },
    });
    expect(disabled.json()).toMatchObject({ status: 403, code: 'account_disabled' });

    const unknown = await http.request('POST', '/v1/auth/token/refresh', {
      body: { refreshToken: randomBytes(32).toString('base64url') },
    });
    expect(unknown.json()).toMatchObject({ status: 401, code: 'invalid_refresh_token' });

    const bare = await testApp.app.inject({
      method: 'POST',
      url: '/v1/auth/login',
      headers: { 'x-forwarded-for': 'nie-adres' },
      payload: {
        identifier: await registerVerified(http),
        password: PASSWORD,
        device: { name: 'Bez wersji', platform: 'web' },
      },
    });
    const tokens = bare.json<{ tokens: { accessToken: string } }>().tokens;
    const sessions = await http.request('GET', '/v1/me/sessions', { token: tokens.accessToken });
    expect(sessions.json<{ items: unknown[] }>().items[0]).toMatchObject({
      ip: null,
      device: { clientVersion: null },
    });
    const events = await http.request('GET', '/v1/me/security-events?limit=1', {
      token: tokens.accessToken,
    });
    const page = events.json<{ items: { createdAt: string }[]; nextBefore: string | null }>();
    expect(page.nextBefore).toBe(page.items[0]?.createdAt);
  });

  it('usunięte konto zwraca 404 dla ważnego jeszcze access tokenu', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    await db.delete(users).where(eq(users.id, await userIdOf(http, tokens.accessToken)));
    expect(
      (await http.request('GET', '/v1/me', { token: tokens.accessToken })).json(),
    ).toMatchObject({
      status: 404,
      code: 'user_not_found',
    });
    const billing = testApp.app.get(BillingService);
    await expect(billing.subscription(randomUUID())).rejects.toMatchObject({
      code: 'user_not_found',
    });
    await expect(testApp.app.get(PrivacyService).purgeDue()).resolves.toBeGreaterThanOrEqual(0);
  });

  it('strażnik bez zadeklarowanego zakresu wymaga tokenu (fail closed)', async () => {
    const guard = new AuthGuard(
      { getAllAndOverride: () => undefined } as unknown as Reflector,
      testApp.app.get(TokenService),
      testApp.app.get(REDIS),
    );
    const context = {
      getHandler: () => undefined,
      getClass: () => undefined,
      switchToHttp: () => ({ getRequest: () => ({ headers: {} }) }),
    } as unknown as ExecutionContext;
    await expect(guard.canActivate(context)).rejects.toMatchObject({ code: 'invalid_token' });
  });
});

describe('OAuth — przypadki brzegowe', () => {
  it('Apple: powrót formularzem z sekretem klienta JWT i blokada wyłączonego konta', async () => {
    const http = client(testApp.app);
    const email = uniqueEmail('apple');
    const start = await http.request('GET', '/v1/auth/oauth/apple/start');
    const location = String(start.headers.location);
    expect(new URL(location).searchParams.get('response_mode')).toBe('form_post');
    const { code, state } = idp.authorize(location, {
      sub: randomUUID(),
      email,
      email_verified: 'true',
    });
    const posted = await testApp.app.inject({
      method: 'POST',
      url: '/v1/auth/oauth/apple/callback',
      headers: { 'content-type': 'application/x-www-form-urlencoded' },
      payload: new URLSearchParams({ code, state }).toString(),
    });
    expect(posted.statusCode).toBe(303);
    const handoff = new URLSearchParams(new URL(String(posted.headers.location)).hash.slice(1));
    await db.update(users).set({ status: 'locked' }).where(eq(users.email, email));
    const exchanged = await http.request('POST', '/v1/auth/oauth/exchange', {
      body: { code: handoff.get('code'), device: DEVICE },
    });
    expect(exchanged.json()).toMatchObject({ status: 403, code: 'account_disabled' });

    const secret = await appleClientSecret({
      clientId: 'pl.nexus.web',
      teamId: 'TEAM123456',
      keyId: 'KEY1234567',
      privateKey: applePem,
    });
    const [header, payload] = secret
      .split('.')
      .slice(0, 2)
      .map(
        (part) => JSON.parse(Buffer.from(part, 'base64url').toString()) as Record<string, unknown>,
      );
    expect(header).toMatchObject({ alg: 'ES256', kid: 'KEY1234567' });
    expect(payload).toMatchObject({
      iss: 'TEAM123456',
      sub: 'pl.nexus.web',
      aud: 'https://appleid.apple.com',
    });
  });

  it('błąd spoza domeny trafia do portalu jako oauth_failed; GitHub bez trybu HTTP', async () => {
    const target = await testApp.app
      .get(OAuthService)
      .handoff(() => Promise.reject(new Error('baza')));
    expect(target.hash).toBe('#error=oauth_failed');
    const providers = createOAuthProviders(
      testConfig({ OAUTH_GITHUB_CLIENT_ID: 'gh', OAUTH_GITHUB_CLIENT_SECRET: 'secret' }),
    );
    const url = await providers.get('github')?.authorizationUrl('https://account.test/cb', {
      codeVerifier: 'v'.repeat(43),
      state: 's',
      nonce: 'n',
    });
    expect(url?.origin).toBe('https://github.com');
  });
});

describe('organizacje i SSO — przypadki brzegowe', () => {
  async function organizationWithSaml(http: Client, token: string) {
    const domain = `edge-${randomBytes(4).toString('hex')}.test`;
    const created = await http.request('POST', '/v1/organizations', {
      token,
      body: { name: 'Edge', slug: `edge-${randomBytes(4).toString('hex')}` },
    });
    const organizationId = created.json<{ id: string }>().id;
    const withDomain = await http.request('PUT', `/v1/organizations/${organizationId}/domain`, {
      token,
      body: { domain },
    });
    const record = withDomain.json<{ domainVerificationRecord: { value: string } }>()
      .domainVerificationRecord;
    const dns = testApp.app.get(DnsTxtResolver);
    const original = dns.resolve.bind(dns);
    dns.resolve = () => Promise.resolve([[record.value]]);
    await http.request('POST', `/v1/organizations/${organizationId}/domain/verify`, { token });
    dns.resolve = original;
    const saml = await http.request('POST', `/v1/organizations/${organizationId}/sso`, {
      token,
      body: {
        protocol: 'saml',
        entryPoint: IDP_ENTRY_POINT,
        idpIssuer: IDP_ISSUER,
        idpCert: IDP_CERT,
      },
    });
    const oidc = await http.request('POST', `/v1/organizations/${organizationId}/sso`, {
      token,
      body: {
        protocol: 'oidc',
        issuer: idp.url,
        clientId: idp.clientId,
        clientSecret: idp.clientSecret,
      },
    });
    return {
      domain,
      organizationId,
      samlId: saml.json<{ id: string }>().id,
      oidcId: oidc.json<{ id: string }>().id,
    };
  }

  it('przekazanie własności, włączenie połączenia i odrzucenie pomylonych powrotów', async () => {
    const http = client(testApp.app);
    const owner = await login(http, await registerVerified(http));
    const { domain, organizationId, samlId, oidcId } = await organizationWithSaml(
      http,
      owner.accessToken,
    );

    // SAML: nowe konto bez nazwy wyświetlanej dostaje adres jako nazwę.
    const start = await http.request('GET', `/v1/auth/sso/${samlId}/start`);
    const email = `nowy-${randomBytes(3).toString('hex')}@${domain}`;
    const assertion = await testApp.app.inject({
      method: 'POST',
      url: `/v1/auth/sso/${samlId}/saml/acs`,
      payload: {
        SAMLResponse: samlResponse(readAuthnRequest(String(start.headers.location)), {
          nameId: 'nowy',
          email,
        }),
      },
    });
    const handoff = new URLSearchParams(new URL(String(assertion.headers.location)).hash.slice(1));
    const exchanged = await http.request('POST', '/v1/auth/oauth/exchange', {
      body: { code: handoff.get('code'), device: DEVICE },
    });
    const memberToken = exchanged.json<{ tokens: { accessToken: string } }>().tokens.accessToken;
    expect((await http.request('GET', '/v1/me', { token: memberToken })).json().displayName).toBe(
      email,
    );
    const memberId = await userIdOf(http, memberToken);

    const promote = await http.request(
      'PATCH',
      `/v1/organizations/${organizationId}/members/${memberId}`,
      {
        token: owner.accessToken,
        body: { role: 'owner' },
      },
    );
    expect(promote.statusCode).toBe(204);
    const ownerId = await userIdOf(http, owner.accessToken);
    const stepDown = await http.request(
      'PATCH',
      `/v1/organizations/${organizationId}/members/${ownerId}`,
      {
        token: owner.accessToken,
        body: { role: 'member' },
      },
    );
    expect(stepDown.statusCode).toBe(204);

    const enable = await http.request(
      'PATCH',
      `/v1/organizations/${organizationId}/sso/${samlId}`,
      {
        token: memberToken,
        body: { enabled: true },
      },
    );
    expect(enable.statusCode).toBe(204);

    const oidcOnSaml = await http.request(
      'GET',
      `/v1/auth/sso/${samlId}/oidc/callback?code=x&state=y`,
    );
    expect(new URL(String(oidcOnSaml.headers.location)).hash).toBe('#error=sso_failed');
    const noState = await http.request('GET', `/v1/auth/sso/${oidcId}/oidc/callback?code=x`);
    expect(new URL(String(noState.headers.location)).hash).toBe('#error=sso_failed');

    // Stan wydany dla innego połączenia OIDC nie działa w tym połączeniu.
    const other = await organizationWithSaml(http, owner.accessToken);
    const otherStart = await http.request('GET', `/v1/auth/sso/${other.oidcId}/start`);
    const otherState = new URL(String(otherStart.headers.location)).searchParams.get('state') ?? '';
    const crossed = await http.request(
      'GET',
      `/v1/auth/sso/${oidcId}/oidc/callback?code=x&state=${otherState}`,
    );
    expect(new URL(String(crossed.headers.location)).hash).toBe('#error=sso_failed');
  });
});

describe('płatności — przypadki brzegowe', () => {
  it('rozpoznaje plan Plus, zdarzenia bez klienta i bez statusu', async () => {
    const http = client(testApp.app);
    const tokens = await login(http, await registerVerified(http));
    const userId = await userIdOf(http, tokens.accessToken);
    const billing = new BillingService(
      db,
      testApp.app.get(REDIS),
      testConfig({
        STRIPE_SECRET_KEY: 'sk_test_x',
        STRIPE_WEBHOOK_SECRET: 'whsec_x',
        STRIPE_PRICE_PLUS: 'price_plus',
        STRIPE_PRICE_BUSINESS: 'price_business',
      }),
      { record: () => Promise.resolve() } as never,
    );
    const eventId = () => `evt_${randomBytes(8).toString('hex')}`;
    await billing.handleEvent({
      id: eventId(),
      type: 'checkout.session.completed',
      data: { object: { id: 'cs', client_reference_id: userId } },
    });
    expect((await billing.subscription(userId)).manageable).toBe(false);
    const customer = `cus_edge_${userId.slice(0, 8)}`;
    await db
      .update(subscriptions)
      .set({ providerCustomerId: customer })
      .where(eq(subscriptions.userId, userId));
    await billing.handleEvent({
      id: eventId(),
      type: 'customer.subscription.updated',
      data: {
        object: {
          id: 'sub',
          customer,
          status: 'active',
          items: { data: [{ price: { id: 'price_plus' } }] },
        },
      },
    });
    expect((await billing.subscription(userId)).plan).toBe('plus');
    await billing.handleEvent({
      id: eventId(),
      type: 'customer.subscription.updated',
      data: { object: { id: 'sub', customer } },
    });
    expect(await billing.subscription(userId)).toMatchObject({ plan: 'free', status: 'canceled' });
  });
});

describe('TOTP', () => {
  it('wyzwanie MFA bez metody passkey nie wydaje opcji WebAuthn', async () => {
    const http = client(testApp.app);
    const email = await registerVerified(http);
    const tokens = await login(http, email);
    const enroll = await http.request('POST', '/v1/me/totp', { token: tokens.accessToken });
    const totp = totpFor(enroll.json<{ secret: string }>().secret);
    await http.request('POST', '/v1/me/totp/confirm', {
      token: tokens.accessToken,
      body: { code: await totp.generate() },
    });
    const challenge = await http.request('POST', '/v1/auth/login', {
      body: { identifier: email, password: PASSWORD, device: DEVICE },
    });
    const options = await http.request('POST', '/v1/auth/mfa/passkey/options', {
      body: { challengeId: challenge.json<{ challengeId: string }>().challengeId },
    });
    expect(options.json()).toMatchObject({ code: 'passkey_rejected' });
  });
});
