import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { randomBytes } from 'node:crypto';
import { SignJWT, exportJWK, generateKeyPair, type CryptoKey } from 'jose';

/**
 * Testowy dostawca tożsamości: OIDC (discovery, JWKS, endpoint tokenu z id_token ES256)
 * oraz API w stylu GitHub (token OAuth, /user, /user/emails). Kod autoryzacyjny wydaje test
 * metodą `authorize`, zastępując stronę logowania dostawcy.
 */
export interface IdpUser {
  sub: string;
  email?: string;
  email_verified?: boolean | string;
  name?: string;
}

interface Grant {
  user: IdpUser;
  nonce: string | undefined;
  codeChallenge: string;
}

export class TestIdp {
  private server!: Server;
  private key!: CryptoKey;
  private jwk!: Record<string, unknown>;
  private readonly grants = new Map<string, Grant>();
  private readonly accessTokens = new Map<string, IdpUser>();
  url = '';
  clientId = 'nexus-test-client';
  clientSecret = 'nexus-test-secret';
  failUserApi = false;

  async start(): Promise<void> {
    const pair = await generateKeyPair('ES256');
    this.key = pair.privateKey;
    this.jwk = { ...(await exportJWK(pair.publicKey)), kid: 'k1', alg: 'ES256', use: 'sig' };
    this.server = createServer((request, response) => {
      let body = '';
      request.on('data', (chunk: Buffer) => (body += chunk.toString()));
      request.on('end', () => {
        void this.handle(request.method ?? 'GET', request.url ?? '/', body).then(
          ([status, payload]) => {
            response.writeHead(status, { 'content-type': 'application/json' });
            response.end(JSON.stringify(payload));
          },
        );
      });
    });
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve));
    this.url = `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`;
  }

  stop(): Promise<void> {
    return new Promise((resolve) => this.server.close(() => resolve()));
  }

  /** Wydaje kod autoryzacyjny dla adresu logowania zbudowanego przez usługę. */
  authorize(authorizationUrl: string, user: IdpUser): { code: string; state: string } {
    const url = new URL(authorizationUrl);
    const code = randomBytes(12).toString('hex');
    this.grants.set(code, {
      user,
      nonce: url.searchParams.get('nonce') ?? undefined,
      codeChallenge: url.searchParams.get('code_challenge') ?? '',
    });
    return { code, state: url.searchParams.get('state') ?? '' };
  }

  private async handle(method: string, path: string, body: string): Promise<[number, unknown]> {
    const url = new URL(path, this.url);
    if (url.pathname === '/.well-known/openid-configuration') {
      return [
        200,
        {
          issuer: this.url,
          authorization_endpoint: `${this.url}/authorize`,
          token_endpoint: `${this.url}/token`,
          jwks_uri: `${this.url}/jwks`,
          response_types_supported: ['code'],
          subject_types_supported: ['public'],
          id_token_signing_alg_values_supported: ['ES256'],
          code_challenge_methods_supported: ['S256'],
        },
      ];
    }
    if (url.pathname === '/jwks') return [200, { keys: [this.jwk] }];
    if (
      method === 'POST' &&
      (url.pathname === '/token' || url.pathname === '/login/oauth/access_token')
    ) {
      const form = new URLSearchParams(body);
      const grant = this.grants.get(form.get('code') ?? '');
      if (grant === undefined || form.get('client_id') !== this.clientId) {
        return [400, { error: 'invalid_grant' }];
      }
      this.grants.delete(form.get('code') ?? '');
      const accessToken = randomBytes(12).toString('hex');
      this.accessTokens.set(accessToken, grant.user);
      const idToken = await new SignJWT({
        ...grant.user,
        ...(grant.nonce === undefined ? {} : { nonce: grant.nonce }),
      })
        .setProtectedHeader({ alg: 'ES256', kid: 'k1' })
        .setIssuer(this.url)
        .setAudience(this.clientId)
        .setSubject(grant.user.sub)
        .setIssuedAt()
        .setExpirationTime('5m')
        .sign(this.key);
      // Endpoint w stylu GitHub nie jest OIDC — odpowiada bez id_token.
      return [
        200,
        url.pathname === '/token'
          ? { access_token: accessToken, token_type: 'Bearer', id_token: idToken }
          : { access_token: accessToken, token_type: 'bearer', scope: 'read:user,user:email' },
      ];
    }
    if (url.pathname === '/user' || url.pathname === '/user/emails') {
      if (this.failUserApi) return [500, {}];
      const user = [...this.accessTokens.values()].at(-1);
      if (user === undefined) return [401, {}];
      if (url.pathname === '/user') {
        return [200, { id: Number(user.sub), login: 'octo', name: user.name ?? null }];
      }
      return [
        200,
        user.email === undefined
          ? []
          : [
              { email: 'secondary@nexus.test', primary: false, verified: true },
              { email: user.email, primary: true, verified: user.email_verified === true },
            ],
      ];
    }
    return [404, {}];
  }
}
