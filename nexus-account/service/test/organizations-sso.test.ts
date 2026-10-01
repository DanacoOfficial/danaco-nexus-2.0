import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { randomBytes, randomUUID } from 'node:crypto';
import { startTestApp, type TestApp } from './app.js';
import { DEVICE, client, login, registerVerified, uniqueEmail, type Client } from './helpers.js';
import { TestIdp } from './oauth-idp.js';
import {
  IDP_CERT,
  IDP_ENTRY_POINT,
  IDP_ISSUER,
  readAuthnRequest,
  samlResponse,
} from './saml-idp.js';
import { DnsTxtResolver } from '../src/organizations/organizations.service.js';

const idp = new TestIdp();
let testApp: TestApp;
let dns: DnsTxtResolver;

beforeAll(async () => {
  await idp.start();
  testApp = await startTestApp({ OAUTH_ALLOW_INSECURE_ISSUERS: 'true' });
  dns = testApp.app.get(DnsTxtResolver);
});
afterAll(async () => {
  await testApp.close();
  await idp.stop();
});

const newDomain = () => `firma-${randomBytes(4).toString('hex')}.test`;

interface Organization {
  id: string;
  domainVerified: boolean;
  domainVerificationRecord: { name: string; value: string } | null;
}

/** Właściciel zakłada organizację i potwierdza domenę rekordem TXT. */
async function verifiedOrganization(http: Client, token: string, domain: string) {
  const created = await http.request('POST', '/v1/organizations', {
    token,
    body: { name: 'Firma Test', slug: `firma-${randomBytes(4).toString('hex')}` },
  });
  expect(created.statusCode).toBe(201);
  const organization = created.json<Organization>();
  const withDomain = await http.request('PUT', `/v1/organizations/${organization.id}/domain`, {
    token,
    body: { domain: domain.toUpperCase() },
  });
  const record = withDomain.json<Organization>().domainVerificationRecord;
  expect(record?.name).toBe(`_nexus-verification.${domain}`);
  const resolve = vi
    .spyOn(dns, 'resolve')
    .mockResolvedValueOnce([['inny-rekord']])
    .mockRejectedValueOnce(new Error('ENOTFOUND'))
    .mockResolvedValueOnce([
      ['v=spf1 -all'],
      [record?.value.slice(0, 10) ?? '', record?.value.slice(10) ?? ''],
    ]);
  for (const expected of ['domain_not_verified', 'domain_not_verified']) {
    const failed = await http.request(
      'POST',
      `/v1/organizations/${organization.id}/domain/verify`,
      { token },
    );
    expect(failed.json()).toMatchObject({ code: expected });
  }
  const verified = await http.request(
    'POST',
    `/v1/organizations/${organization.id}/domain/verify`,
    {
      token,
    },
  );
  expect(verified.json()).toMatchObject({ domainVerified: true, domainVerificationRecord: null });
  expect(resolve).toHaveBeenCalledWith(`_nexus-verification.${domain}`);
  resolve.mockRestore();
  return organization.id;
}

async function exchange(http: Client, location: string) {
  const code = new URLSearchParams(new URL(location).hash.slice(1)).get('code') ?? '';
  return http.request('POST', '/v1/auth/oauth/exchange', { body: { code, device: DEVICE } });
}

describe('organizacje', () => {
  it('zarządza członkami i rolami, chroniąc ostatniego właściciela', async () => {
    const http = client(testApp.app);
    const owner = await login(http, await registerVerified(http));
    const memberEmail = await registerVerified(http);
    const member = await login(http, memberEmail);
    const slug = `org-${randomBytes(4).toString('hex')}`;
    const created = await http.request('POST', '/v1/organizations', {
      token: owner.accessToken,
      body: { name: 'Zespół', slug },
    });
    const organization = created.json<Organization & { role: string }>();
    expect(organization).toMatchObject({ role: 'owner', domain: null, domainVerified: false });
    const duplicate = await http.request('POST', '/v1/organizations', {
      token: owner.accessToken,
      body: { name: 'Inny', slug },
    });
    expect(duplicate.json()).toMatchObject({ status: 409, code: 'slug_taken' });

    const outsider = await http.request('GET', `/v1/organizations/${organization.id}`, {
      token: member.accessToken,
    });
    expect(outsider.json()).toMatchObject({ status: 404, code: 'organization_not_found' });

    // Członkostwo powstaje przy logowaniu SSO; tu — bezpośrednio przez usługę.
    const memberProfile = await http.request('GET', '/v1/me', { token: member.accessToken });
    const memberId = memberProfile.json<{ id: string }>().id;
    const { OrganizationsService } = await import('../src/organizations/organizations.service.js');
    await testApp.app.get(OrganizationsService).ensureMember(organization.id, memberId);

    const list = await http.request('GET', '/v1/organizations', { token: member.accessToken });
    expect(list.json<{ items: { role: string }[] }>().items).toEqual([
      expect.objectContaining({ id: organization.id, role: 'member' }),
    ]);
    const asMember = await http.request('GET', `/v1/organizations/${organization.id}/sso`, {
      token: member.accessToken,
    });
    expect(asMember.json()).toMatchObject({ status: 403, code: 'organization_forbidden' });

    const ownerProfile = await http.request('GET', '/v1/me', { token: owner.accessToken });
    const ownerId = ownerProfile.json<{ id: string }>().id;
    const leaveAlone = await http.request(
      'DELETE',
      `/v1/organizations/${organization.id}/members/${ownerId}`,
      { token: owner.accessToken },
    );
    expect(leaveAlone.json()).toMatchObject({ code: 'last_owner' });
    const demoteSelf = await http.request(
      'PATCH',
      `/v1/organizations/${organization.id}/members/${ownerId}`,
      { token: owner.accessToken, body: { role: 'admin' } },
    );
    expect(demoteSelf.json()).toMatchObject({ code: 'last_owner' });

    const promote = await http.request(
      'PATCH',
      `/v1/organizations/${organization.id}/members/${memberId}`,
      { token: owner.accessToken, body: { role: 'admin' } },
    );
    expect(promote.statusCode).toBe(204);
    const adminPromotesOwner = await http.request(
      'PATCH',
      `/v1/organizations/${organization.id}/members/${memberId}`,
      { token: member.accessToken, body: { role: 'owner' } },
    );
    expect(adminPromotesOwner.json()).toMatchObject({ code: 'organization_forbidden' });
    const adminRemovesOwner = await http.request(
      'DELETE',
      `/v1/organizations/${organization.id}/members/${ownerId}`,
      { token: member.accessToken },
    );
    expect(adminRemovesOwner.json()).toMatchObject({ code: 'organization_forbidden' });

    const members = await http.request('GET', `/v1/organizations/${organization.id}/members`, {
      token: member.accessToken,
    });
    expect(members.json<{ items: unknown[] }>().items).toHaveLength(2);
    const leave = await http.request(
      'DELETE',
      `/v1/organizations/${organization.id}/members/${memberId}`,
      { token: member.accessToken },
    );
    expect(leave.statusCode).toBe(204);

    const verifyWithoutDomain = await http.request(
      'POST',
      `/v1/organizations/${organization.id}/domain/verify`,
      { token: owner.accessToken },
    );
    expect(verifyWithoutDomain.json()).toMatchObject({ code: 'domain_missing' });
  });

  it('nie przypisuje domeny zajętej przez inną organizację', async () => {
    const http = client(testApp.app);
    const domain = newDomain();
    const first = await login(http, await registerVerified(http));
    await verifiedOrganization(http, first.accessToken, domain);
    const second = await login(http, await registerVerified(http));
    const other = await http.request('POST', '/v1/organizations', {
      token: second.accessToken,
      body: { name: 'Druga', slug: `druga-${randomBytes(4).toString('hex')}` },
    });
    const taken = await http.request(
      'PUT',
      `/v1/organizations/${other.json<Organization>().id}/domain`,
      {
        token: second.accessToken,
        body: { domain },
      },
    );
    expect(taken.json()).toMatchObject({ status: 409, code: 'domain_taken' });
  });
});

describe('SSO organizacji', () => {
  it('OIDC: wykrywa połączenie po domenie, zakłada konto członka i odrzuca obcą domenę', async () => {
    const http = client(testApp.app);
    const domain = newDomain();
    const admin = await login(http, await registerVerified(http));
    const organizationId = await verifiedOrganization(http, admin.accessToken, domain);

    const connection = await http.request('POST', `/v1/organizations/${organizationId}/sso`, {
      token: admin.accessToken,
      body: {
        protocol: 'oidc',
        issuer: idp.url,
        clientId: idp.clientId,
        clientSecret: idp.clientSecret,
      },
    });
    expect(connection.statusCode).toBe(201);
    const connectionId = connection.json<{ id: string }>().id;
    const list = await http.request('GET', `/v1/organizations/${organizationId}/sso`, {
      token: admin.accessToken,
    });
    expect(JSON.stringify(list.json())).not.toContain(idp.clientSecret);

    const discovered = await http.request('POST', '/v1/auth/sso/discover', {
      body: { email: `jan@${domain}` },
    });
    expect(discovered.json()).toEqual({ connection: { connectionId, protocol: 'oidc' } });
    const none = await http.request('POST', '/v1/auth/sso/discover', {
      body: { email: uniqueEmail() },
    });
    expect(none.json()).toEqual({ connection: null });

    const email = `jan-${randomBytes(3).toString('hex')}@${domain}`;
    const start = await http.request('GET', `/v1/auth/sso/${connectionId}/start`);
    const { code, state } = idp.authorize(String(start.headers.location), {
      sub: `emp-${randomUUID()}`,
      email,
      name: 'Jan Firmowy',
    });
    const callback = await http.request(
      'GET',
      `/v1/auth/sso/${connectionId}/oidc/callback?code=${code}&state=${state}`,
    );
    const signedIn = await exchange(http, String(callback.headers.location));
    const tokens = signedIn.json<{ tokens: { accessToken: string } }>().tokens;
    expect(
      (await http.request('GET', '/v1/me', { token: tokens.accessToken })).json(),
    ).toMatchObject({
      email,
      plan: 'business',
      emailVerified: true,
    });
    const orgs = await http.request('GET', '/v1/organizations', { token: tokens.accessToken });
    expect(orgs.json<{ items: { id: string; role: string }[] }>().items).toEqual([
      expect.objectContaining({ id: organizationId, role: 'member' }),
    ]);

    const foreignStart = await http.request('GET', `/v1/auth/sso/${connectionId}/start`);
    const foreign = idp.authorize(String(foreignStart.headers.location), {
      sub: `emp-${randomUUID()}`,
      email: 'ktos@gmail.test',
    });
    const rejected = await http.request(
      'GET',
      `/v1/auth/sso/${connectionId}/oidc/callback?code=${foreign.code}&state=${foreign.state}`,
    );
    expect(new URL(String(rejected.headers.location)).hash).toBe('#error=sso_domain_mismatch');

    const badState = await http.request(
      'GET',
      `/v1/auth/sso/${connectionId}/oidc/callback?code=x&state=nieznany`,
    );
    expect(new URL(String(badState.headers.location)).hash).toBe('#error=sso_failed');
    const badCodeStart = await http.request('GET', `/v1/auth/sso/${connectionId}/start`);
    const badCodeState = new URL(String(badCodeStart.headers.location)).searchParams.get('state');
    const badCode = await http.request(
      'GET',
      `/v1/auth/sso/${connectionId}/oidc/callback?code=nieznany&state=${badCodeState ?? ''}`,
    );
    expect(new URL(String(badCode.headers.location)).hash).toBe('#error=sso_failed');
    const samlOnOidc = await testApp.app.inject({
      method: 'POST',
      url: `/v1/auth/sso/${connectionId}/saml/acs`,
      payload: { SAMLResponse: 'eA==' },
    });
    expect(new URL(String(samlOnOidc.headers.location)).hash).toBe('#error=sso_failed');
    const metadataOnOidc = await http.request('GET', `/v1/auth/sso/${connectionId}/saml/metadata`);
    expect(metadataOnOidc.statusCode).toBe(401);

    const disabled = await http.request(
      'PATCH',
      `/v1/organizations/${organizationId}/sso/${connectionId}`,
      { token: admin.accessToken, body: { enabled: false } },
    );
    expect(disabled.statusCode).toBe(204);
    const unavailable = await http.request('GET', `/v1/auth/sso/${connectionId}/start`);
    expect(unavailable.json()).toMatchObject({ status: 404, code: 'sso_unavailable' });
    const missing = await http.request(
      'PATCH',
      `/v1/organizations/${organizationId}/sso/${randomUUID()}`,
      { token: admin.accessToken, body: { enabled: true } },
    );
    expect(missing.statusCode).toBe(404);
  });

  it('SAML 2.0: podpisana asercja loguje i wiąże istniejące konto z domeny, reszta jest odrzucana', async () => {
    const http = client(testApp.app);
    const domain = newDomain();
    const admin = await login(http, await registerVerified(http));
    const organizationId = await verifiedOrganization(http, admin.accessToken, domain);
    const connection = await http.request('POST', `/v1/organizations/${organizationId}/sso`, {
      token: admin.accessToken,
      body: {
        protocol: 'saml',
        entryPoint: IDP_ENTRY_POINT,
        idpIssuer: IDP_ISSUER,
        idpCert: IDP_CERT,
      },
    });
    const connectionId = connection.json<{ id: string }>().id;

    const metadata = await http.request('GET', `/v1/auth/sso/${connectionId}/saml/metadata`);
    expect(metadata.headers['content-type']).toContain('application/samlmetadata+xml');
    expect(metadata.body).toContain(`/v1/auth/sso/${connectionId}/saml/acs`);

    const existing = await registerVerified(
      http,
      `anna-${randomBytes(3).toString('hex')}@${domain}`,
    );
    const acs = (samlResponseBody: string) =>
      testApp.app.inject({
        method: 'POST',
        url: `/v1/auth/sso/${connectionId}/saml/acs`,
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        payload: new URLSearchParams({ SAMLResponse: samlResponseBody }).toString(),
      });
    const begin = async () => {
      const start = await http.request('GET', `/v1/auth/sso/${connectionId}/start`);
      expect(String(start.headers.location)).toContain(IDP_ENTRY_POINT);
      return readAuthnRequest(String(start.headers.location));
    };

    const request = await begin();
    const ok = await acs(
      samlResponse(request, { nameId: 'anna-persistent', email: existing, displayName: 'Anna' }),
    );
    expect(ok.statusCode).toBe(303);
    const signedIn = await exchange(http, String(ok.headers.location));
    const tokens = signedIn.json<{ tokens: { accessToken: string } }>().tokens;
    expect((await http.request('GET', '/v1/me', { token: tokens.accessToken })).json().email).toBe(
      existing,
    );

    const replay = await acs(samlResponse(request, { nameId: 'anna-persistent', email: existing }));
    expect(new URL(String(replay.headers.location)).hash).toBe('#error=sso_failed');
    const unsigned = await acs(
      samlResponse(await begin(), { nameId: 'x', email: existing, sign: false }),
    );
    expect(new URL(String(unsigned.headers.location)).hash).toBe('#error=sso_failed');
    const wrongAudience = await acs(
      samlResponse(await begin(), {
        nameId: 'x',
        email: existing,
        audience: 'https://inny-sp.test',
      }),
    );
    expect(new URL(String(wrongAudience.headers.location)).hash).toBe('#error=sso_failed');
    const noEmail = await acs(samlResponse(await begin(), { nameId: 'bez-adresu' }));
    expect(new URL(String(noEmail.headers.location)).hash).toBe('#error=sso_domain_mismatch');

    // Ponowne logowanie tą samą tożsamością nie tworzy nowego powiązania.
    const again = await acs(
      samlResponse(await begin(), { nameId: 'anna-persistent', email: existing }),
    );
    const secondLogin = await exchange(http, String(again.headers.location));
    expect(secondLogin.statusCode).toBe(200);
  });
});
