import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomBytes } from 'node:crypto';
import { startTestApp, type TestApp } from './app.js';
import { client, login, registerVerified, uniqueEmail, type Client } from './helpers.js';
import { lastMailTo, tokenFromLink } from './mail.js';
import { childPolicies } from '../src/families/profile-policy.service.js';

let testApp: TestApp;
let http: Client;

beforeAll(async () => {
  testApp = await startTestApp();
  http = client(testApp.app);
});
afterAll(() => testApp.close());

interface Account {
  email: string;
  token: string;
  userId: string;
}

async function account(prefix: string): Promise<Account> {
  // Osobny adres klienta na konto: limity rejestracji i logowania są liczone per IP.
  const own = client(testApp.app);
  const email = await registerVerified(own, uniqueEmail(prefix));
  const token = (await login(own, email)).accessToken;
  const me = await http.request('GET', '/v1/me', { token });
  return { email, token, userId: me.json<{ id: string }>().id };
}

async function inviteAndAccept(parent: Account, member: Account, role: 'parent' | 'child') {
  const invited = await http.request('POST', '/v1/families/invitations', {
    token: parent.token,
    body: { email: member.email, role, locale: 'en' },
  });
  expect(invited.statusCode).toBe(204);
  const mail = await lastMailTo(member.email);
  expect(mail.subject).toBe('Family invitation — Nexus One');
  return http.request('POST', '/v1/families/invitations/accept', {
    token: member.token,
    body: { token: tokenFromLink(mail.text) },
  });
}

const profilePolicy = async (token: string) =>
  (await http.request('GET', '/v1/browser/profile-policy', { token })).json<{
    kind: string;
    organization: { name: string } | null;
    policies: Record<string, unknown>;
  }>();

describe('rodziny i profile rodzinne', () => {
  it('rodzic zaprasza dziecko, ustawia zasady; przeglądarka dziecka dostaje zasady Chromium', async () => {
    const parent = await account('rodzic');
    const child = await account('dziecko');
    const stranger = await account('obcy');

    expect((await http.request('GET', '/v1/families/me', { token: parent.token })).statusCode).toBe(
      404,
    );
    expect((await profilePolicy(parent.token)).kind).toBe('personal');
    const created = await http.request('POST', '/v1/families', { token: parent.token });
    expect(created.statusCode).toBe(201);
    expect(created.json()).toMatchObject({ role: 'parent', members: [{ role: 'parent' }] });
    expect(
      (await http.request('POST', '/v1/families', { token: parent.token })).json(),
    ).toMatchObject({ code: 'family_exists' });

    const joined = await inviteAndAccept(parent, child, 'child');
    expect(joined.statusCode).toBe(200);
    expect(joined.json<{ members: unknown[] }>().members).toHaveLength(2);

    // Domyślne ustawienia dziecka: lista blokowanych (pusta), SafeSearch, bez incognito.
    expect(await profilePolicy(child.token)).toEqual({
      kind: 'family',
      organization: null,
      policies: {
        IncognitoModeAvailability: 1,
        BrowserGuestModeEnabled: false,
        ForceGoogleSafeSearch: true,
        ForceYouTubeRestrict: 1,
        URLBlocklist: [],
      },
    });

    const settingsUrl = `/v1/families/members/${child.userId}/settings`;
    const updated = await http.request('PUT', settingsUrl, {
      token: parent.token,
      body: {
        mode: 'allowlist',
        allowedSites: ['szkola.edu.pl', 'https://*.wikipedia.org'],
        blockedSites: [],
        safeSearch: true,
      },
    });
    expect(updated.statusCode).toBe(200);
    expect(updated.json()).toMatchObject({ mode: 'allowlist' });
    expect((await profilePolicy(child.token)).policies).toMatchObject({
      URLBlocklist: ['*'],
      URLAllowlist: [
        'chrome://nexus-newtab',
        'chrome://newtab',
        'szkola.edu.pl',
        'https://*.wikipedia.org',
      ],
    });

    // Dziecko widzi swoje ustawienia, ale nie może ich zmienić ani opuścić rodziny.
    expect((await http.request('GET', settingsUrl, { token: child.token })).statusCode).toBe(200);
    expect(
      (
        await http.request('PUT', settingsUrl, {
          token: child.token,
          body: { mode: 'blocklist', allowedSites: [], blockedSites: [], safeSearch: false },
        })
      ).json(),
    ).toMatchObject({ code: 'family_forbidden' });
    expect(
      (await http.request('DELETE', `/v1/families/members/${child.userId}`, { token: child.token }))
        .statusCode,
    ).toBe(403);
    // Osoba spoza rodziny nie widzi ustawień.
    expect((await http.request('GET', settingsUrl, { token: stranger.token })).statusCode).toBe(
      404,
    );
    expect(
      (
        await http.request('GET', `/v1/families/members/${parent.userId}/settings`, {
          token: parent.token,
        })
      ).statusCode,
    ).toBe(404);

    // Nieprawidłowe wzorce adresów są odrzucane.
    expect(
      (
        await http.request('PUT', settingsUrl, {
          token: parent.token,
          body: {
            mode: 'blocklist',
            allowedSites: [],
            blockedSites: ['zła domena'],
            safeSearch: true,
          },
        })
      ).statusCode,
    ).toBe(400);

    // Usunięcie dziecka zdejmuje zasady rodzinne.
    expect(
      (
        await http.request('DELETE', `/v1/families/members/${child.userId}`, {
          token: parent.token,
        })
      ).statusCode,
    ).toBe(204);
    expect((await profilePolicy(child.token)).kind).toBe('personal');
    expect(
      (
        await http.request('DELETE', `/v1/families/members/${child.userId}`, {
          token: parent.token,
        })
      ).statusCode,
    ).toBe(404);
  });

  it('zaproszenie: tylko adresat i tylko raz; rodzina zachowuje rodzica', async () => {
    const parent = await account('rodzic2');
    const second = await account('rodzic3');
    const other = await account('inny');
    await http.request('POST', '/v1/families', { token: parent.token });

    const invited = await http.request('POST', '/v1/families/invitations', {
      token: parent.token,
      body: { email: second.email, role: 'parent' },
    });
    expect(invited.statusCode).toBe(204);
    const mail = await lastMailTo(second.email);
    expect(mail.subject).toBe('Zaproszenie do rodziny — Nexus One');
    const token = tokenFromLink(mail.text);
    expect(
      (
        await http.request('POST', '/v1/families/invitations/accept', {
          token: other.token,
          body: { token },
        })
      ).json(),
    ).toMatchObject({ code: 'invitation_invalid' });
    expect(
      (
        await http.request('POST', '/v1/families/invitations/accept', {
          token: second.token,
          body: { token },
        })
      ).statusCode,
    ).toBe(200);
    expect(
      (
        await http.request('POST', '/v1/families/invitations/accept', {
          token: second.token,
          body: { token },
        })
      ).statusCode,
    ).toBe(400);

    // Konto w rodzinie nie przyjmie drugiego zaproszenia ani nie założy nowej rodziny.
    const otherFamily = await account('rodzic4');
    await http.request('POST', '/v1/families', { token: otherFamily.token });
    expect((await inviteAndAccept(otherFamily, second, 'child')).json()).toMatchObject({
      code: 'family_exists',
    });

    // Tylko rodzic zaprasza; ostatni rodzic nie może zostać usunięty.
    const child = await account('dziecko2');
    await inviteAndAccept(parent, child, 'child');
    expect(
      (
        await http.request('POST', '/v1/families/invitations', {
          token: child.token,
          body: { email: other.email, role: 'child' },
        })
      ).statusCode,
    ).toBe(403);
    expect(
      (
        await http.request('POST', '/v1/families/invitations', {
          token: other.token,
          body: { email: child.email, role: 'child' },
        })
      ).statusCode,
    ).toBe(404);
    expect(
      (
        await http.request('DELETE', `/v1/families/members/${second.userId}`, {
          token: parent.token,
        })
      ).statusCode,
    ).toBe(204);
    expect(
      (
        await http.request('DELETE', `/v1/families/members/${parent.userId}`, {
          token: parent.token,
        })
      ).json(),
    ).toMatchObject({ code: 'last_parent' });
  });

  it('konto firmowe: zasady organizacji mają pierwszeństwo, ustawia je administrator', async () => {
    const owner = await account('wlasciciel');
    const member = await account('pracownik');
    const organization = (
      await http.request('POST', '/v1/organizations', {
        token: owner.token,
        body: { name: 'Szkoła Test', slug: `szkola-${randomBytes(4).toString('hex')}` },
      })
    ).json<{ id: string }>();
    const url = `/v1/organizations/${organization.id}/browser-policies`;
    expect((await http.request('GET', url, { token: owner.token })).json()).toEqual({});
    expect(await profilePolicy(owner.token)).toEqual({
      kind: 'business',
      organization: { id: organization.id, name: 'Szkoła Test' },
      policies: {},
    });

    const policies = {
      URLBlocklist: ['gry.example'],
      IncognitoModeAvailability: 1,
      PasswordManagerEnabled: false,
      ExtensionInstallBlocklist: ['*'],
      ExtensionInstallForcelist: [
        `${'a'.repeat(32)};https://clients2.google.com/service/update2/crx`,
      ],
      BrowserSignin: 2,
    };
    expect(
      (await http.request('PUT', url, { token: owner.token, body: policies })).statusCode,
    ).toBe(200);
    expect((await http.request('GET', url, { token: owner.token })).json()).toEqual(policies);
    expect((await profilePolicy(owner.token)).policies).toEqual(policies);
    // Nieznane zasady i złe wartości są odrzucane.
    expect(
      (
        await http.request('PUT', url, {
          token: owner.token,
          body: { DeveloperToolsAvailability: 1 },
        })
      ).statusCode,
    ).toBe(400);
    expect(
      (
        await http.request('PUT', url, {
          token: owner.token,
          body: { IncognitoModeAvailability: 5 },
        })
      ).statusCode,
    ).toBe(400);

    // Zwykły członek nie odczyta ani nie zmieni zasad organizacji.
    const ownerFamily = await http.request('POST', '/v1/families', { token: owner.token });
    expect(ownerFamily.statusCode).toBe(201);
    await testApp.app
      .get((await import('../src/organizations/organizations.service.js')).OrganizationsService)
      .ensureMember(organization.id, member.userId);
    expect((await http.request('GET', url, { token: member.token })).statusCode).toBe(403);
    expect((await profilePolicy(member.token)).kind).toBe('business');
  });

  it('rodzeństwo nie widzi swoich ustawień; ustawienia tylko dla dzieci; brak zapisu → wartości domyślne', async () => {
    const parent = await account('rodzic5');
    const first = await account('dziecko3');
    const second = await account('dziecko4');
    await http.request('POST', '/v1/families', { token: parent.token });
    await inviteAndAccept(parent, first, 'child');
    await inviteAndAccept(parent, second, 'child');
    expect(
      (
        await http.request('GET', `/v1/families/members/${second.userId}/settings`, {
          token: first.token,
        })
      ).json(),
    ).toMatchObject({ code: 'family_forbidden' });
    expect(
      (
        await http.request('PUT', `/v1/families/members/${parent.userId}/settings`, {
          token: parent.token,
          body: { mode: 'blocklist', allowedSites: [], blockedSites: [], safeSearch: true },
        })
      ).statusCode,
    ).toBe(404);

    const { DATABASE } = await import('../src/database/database.module.js');
    const { childSettings } = await import('../src/database/schema.js');
    const { eq } = await import('drizzle-orm');
    const db = testApp.app.get<import('../src/database/database.module.js').Database>(DATABASE);
    await db.delete(childSettings).where(eq(childSettings.userId, first.userId));
    expect(
      (
        await http.request('GET', `/v1/families/members/${first.userId}/settings`, {
          token: parent.token,
        })
      ).json(),
    ).toEqual({
      mode: 'blocklist',
      allowedSites: [],
      blockedSites: [],
      safeSearch: true,
      updatedAt: null,
    });
    expect((await profilePolicy(first.token)).policies).toMatchObject({ URLBlocklist: [] });
  });

  it('zasady dziecka w trybie listy blokowanych bez SafeSearch', () => {
    expect(
      childPolicies({
        mode: 'blocklist',
        allowedSites: [],
        blockedSites: ['example.com'],
        safeSearch: false,
      }),
    ).toEqual({
      IncognitoModeAvailability: 1,
      BrowserGuestModeEnabled: false,
      ForceGoogleSafeSearch: false,
      ForceYouTubeRestrict: 0,
      URLBlocklist: ['example.com'],
    });
  });
});
