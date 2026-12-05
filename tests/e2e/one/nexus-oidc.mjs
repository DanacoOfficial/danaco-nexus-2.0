// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/nexus-oidc.mjs
// Responsibility:   Implements nexus-oidc.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — dostawca OIDC Danaco Nexus w testach E2E (dublet testowy). Odwzorowuje zachowanie opisane w raporcie
// etapu Nexusa „Dostawca OIDC i API Nexusa” (raport `audyt/nexus-one/e1/RAPORT-E1.md`, materiał usunięty z serwera): kod autoryzacji z PKCE S256 ważny 60 s
// i jednorazowy, `iss` w powrocie (RFC 9207), access token ES256 `at+jwt` z odbiorcami według zakresów,
// ID token z `nonce` i oświadczeniami planu, refresh token rotowany przy każdym użyciu — ponowne użycie unieważnia
// całą rodzinę (urządzenie), tak samo unieważnienie przez `/oauth/revoke` (RFC 7009). Ekran logowania ma przyciski
// „Zezwól” i „Odmów”.

import {createHash, createSign, generateKeyPairSync, randomBytes, randomUUID} from 'node:crypto';
import {createServer} from 'node:http';

const CLIENT_ID = 'nexus-one-desktop';
const CALLBACK_PATH = '/oauth/nexus-one/callback';
const CODE_LIFETIME_MS = 60_000;
const ACCESS_LIFETIME_S = 900;

const base64url = (value) => Buffer.from(value).toString('base64url');
const sha256 = (value) => createHash('sha256').update(value).digest('base64url');
const token = () => randomBytes(32).toString('base64url');

export class NexusOidcProvider {
  constructor() {
    const {privateKey, publicKey} = generateKeyPairSync('ec', {namedCurve: 'P-256'});
    this.privateKey = privateKey;
    this.kid = randomBytes(8).toString('hex');
    this.jwk = {...publicKey.export({format: 'jwk'}), kid: this.kid, alg: 'ES256', use: 'sig'};
    this.accounts = new Map();
    this.codes = new Map();
    // Skrót refresh tokenu → {family, used}; rodzina → {sub, revoked}.
    this.refreshTokens = new Map();
    this.families = new Map();
    this.stats = {authorizations: 0, exchanges: 0, refreshes: 0, reuses: 0, revocations: 0};
  }

  // Konto Nexusa; `plan` pusty — konto bez aktywnej usługi (`nexus_active=false`).
  addAccount({email, name = 'Test Nexus', plan = 'pro'}) {
    const account = {sub: randomUUID(), email, name, plan, active: plan !== ''};
    this.accounts.set(email, account);
    return account;
  }

  async start() {
    this.server = createServer((request, response) => {
      this.handle(request, response).catch((error) => {
        response.writeHead(500, {'content-type': 'application/json'});
        response.end(JSON.stringify({error: 'server_error', error_description: String(error)}));
      });
    });
    await new Promise((resolve) => this.server.listen(0, '127.0.0.1', resolve));
    this.issuer = `http://127.0.0.1:${this.server.address().port}`;
    return this.issuer;
  }

  stop() {
    this.server?.close();
  }

  jwt(header, claims) {
    const input = `${base64url(JSON.stringify({alg: 'ES256', kid: this.kid, ...header}))}.${base64url(JSON.stringify(claims))}`;
    const signature = createSign('SHA256').update(input).sign({key: this.privateKey, dsaEncoding: 'ieee-p1363'});
    return `${input}.${signature.toString('base64url')}`;
  }

  issueTokens(account, family, scope, nonce) {
    const now = Math.floor(Date.now() / 1000);
    const scopes = scope.split(' ');
    const audience = [
      ...(scopes.some((value) => ['nexus.assistant', 'nexus.cloud', 'nexus.browser_policy'].includes(value)) ? ['nexus-api'] : []),
      ...(scopes.includes('nexus.sync') ? ['nexus-one-sync'] : []),
    ];
    const refresh = token();
    this.refreshTokens.set(sha256(refresh), {family, used: false, scope});
    const body = {
      token_type: 'Bearer',
      expires_in: ACCESS_LIFETIME_S,
      scope,
      access_token: this.jwt({typ: 'at+jwt'}, {
        iss: this.issuer, sub: account.sub, aud: audience, scope, client_id: CLIENT_ID,
        iat: now, exp: now + ACCESS_LIFETIME_S, jti: randomUUID(),
      }),
      refresh_token: refresh,
    };
    if (nonce !== undefined) {
      body.id_token = this.jwt({typ: 'JWT'}, {
        iss: this.issuer, sub: account.sub, aud: CLIENT_ID, nonce, auth_time: now, iat: now, exp: now + ACCESS_LIFETIME_S,
        email: account.email, email_verified: true, name: account.name, locale: 'pl',
        nexus_plan: account.plan, nexus_active: account.active,
      });
    }
    return body;
  }

  async handle(request, response) {
    const url = new URL(request.url, this.issuer);
    const json = (status, body) => {
      response.writeHead(status, {'content-type': 'application/json', 'cache-control': 'no-store'});
      response.end(JSON.stringify(body));
    };
    if (url.pathname === '/.well-known/jwks.json') {
      return json(200, {keys: [this.jwk]});
    }
    if (url.pathname === '/oauth/authorize' && request.method === 'GET') {
      const params = url.searchParams;
      if (params.get('client_id') !== CLIENT_ID || params.get('redirect_uri') !== `${this.issuer}${CALLBACK_PATH}` ||
          params.get('response_type') !== 'code' || params.get('code_challenge_method') !== 'S256' ||
          !/^[A-Za-z0-9_-]{43}$/.test(params.get('code_challenge') ?? '')) {
        return json(400, {error: 'invalid_request'});
      }
      const hidden = [...params].map(([key, value]) =>
        `<input type="hidden" name="${key}" value="${value.replaceAll('"', '&quot;')}">`).join('');
      response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
      return response.end(`<!doctype html><title>Logowanie Nexus</title><form method="post" action="/oauth/authorize">
${hidden}<input name="email" type="email" required><button name="decision" value="allow">Zezwól</button>
<button name="decision" value="deny" formnovalidate>Odmów</button></form>`);
    }
    const form = request.method === 'POST' ? new URLSearchParams(await readBody(request)) : null;
    if (url.pathname === '/oauth/authorize' && form) {
      const callback = new URL(form.get('redirect_uri'));
      callback.searchParams.set('state', form.get('state'));
      callback.searchParams.set('iss', this.issuer);
      const account = this.accounts.get(form.get('email') ?? '');
      if (form.get('decision') !== 'allow' || !account) {
        callback.searchParams.set('error', 'access_denied');
      } else {
        const code = token();
        this.codes.set(sha256(code), {
          account, challenge: form.get('code_challenge'), nonce: form.get('nonce'), scope: form.get('scope'),
          redirectUri: form.get('redirect_uri'), expires: Date.now() + CODE_LIFETIME_MS,
        });
        callback.searchParams.set('code', code);
        this.stats.authorizations += 1;
      }
      response.writeHead(302, {location: callback.toString()});
      return response.end();
    }
    if (url.pathname === '/oauth/token' && form) {
      if (form.get('client_id') !== CLIENT_ID) {
        return json(401, {error: 'invalid_client'});
      }
      if (form.get('grant_type') === 'authorization_code') {
        const key = sha256(form.get('code') ?? '');
        const grant = this.codes.get(key);
        this.codes.delete(key);
        if (!grant || grant.expires < Date.now() || grant.redirectUri !== form.get('redirect_uri') ||
            sha256(form.get('code_verifier') ?? '') !== grant.challenge) {
          return json(400, {error: 'invalid_grant'});
        }
        const family = randomUUID();
        this.families.set(family, {sub: grant.account.sub, revoked: false});
        this.stats.exchanges += 1;
        return json(200, this.issueTokens(grant.account, family, grant.scope, grant.nonce));
      }
      if (form.get('grant_type') === 'refresh_token') {
        const entry = this.refreshTokens.get(sha256(form.get('refresh_token') ?? ''));
        const family = entry && this.families.get(entry.family);
        if (!entry || !family || family.revoked) {
          return json(400, {error: 'invalid_grant'});
        }
        if (entry.used) {
          // Ponowne użycie zrotowanego tokenu: unieważnienie całej rodziny (urządzenia).
          family.revoked = true;
          this.stats.reuses += 1;
          return json(400, {error: 'invalid_grant'});
        }
        entry.used = true;
        this.stats.refreshes += 1;
        const account = [...this.accounts.values()].find((candidate) => candidate.sub === family.sub);
        return json(200, this.issueTokens(account, entry.family, entry.scope));
      }
      return json(400, {error: 'unsupported_grant_type'});
    }
    if (url.pathname === '/oauth/revoke' && form) {
      if (form.get('client_id') !== CLIENT_ID) {
        return json(401, {error: 'invalid_client'});
      }
      const entry = this.refreshTokens.get(sha256(form.get('token') ?? ''));
      const family = entry && this.families.get(entry.family);
      if (family && !family.revoked) {
        family.revoked = true;
        this.stats.revocations += 1;
      }
      response.writeHead(200, {'cache-control': 'no-store'});
      return response.end();
    }
    if (url.pathname === '/oauth/userinfo') {
      const [, payload] = /^Bearer [^.]+\.([^.]+)\./.exec(request.headers.authorization ?? '') ?? [];
      const claims = payload && JSON.parse(Buffer.from(payload, 'base64url').toString());
      const account = claims && [...this.accounts.values()].find((candidate) => candidate.sub === claims.sub);
      if (!account || claims.iss !== this.issuer || claims.exp < Date.now() / 1000) {
        return json(401, {error: 'invalid_token'});
      }
      return json(200, {sub: account.sub, email: account.email, email_verified: true, name: account.name, locale: 'pl'});
    }
    return json(404, {error: 'not_found'});
  }
}

function readBody(request) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    request.on('data', (chunk) => chunks.push(chunk));
    request.on('end', () => resolve(Buffer.concat(chunks).toString()));
    request.on('error', reject);
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
