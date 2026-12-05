// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/fake-nexus.ts
// Responsibility:   Implements fake-nexus.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createServer, type Server } from 'node:http';
import { randomUUID } from 'node:crypto';
import { SignJWT, exportJWK, generateKeyPair, type CryptoKey } from 'jose';

export const ISSUER = 'https://nexus.test';
export const KID = 'test-es256';

export interface TokenOptions {
  sub?: string;
  issuer?: string;
  audience?: string | string[];
  scope?: string;
  typ?: string;
  expiresIn?: string;
  key?: CryptoKey;
}

export interface UpstreamCall {
  body: URLSearchParams;
  forwardedFor: string | string[] | undefined;
}

/**
 * Klasa udaje dostawcę OIDC Nexus Home po HTTP: klucze publiczne (JWKS), punkt tokenów, unieważniania i profilu.
 * Podpisuje access tokeny kluczem ES256, którego publiczna część jest w JWKS.
 */
export class FakeNexus {
  readonly tokenCalls: UpstreamCall[] = [];
  readonly revokeCalls: URLSearchParams[] = [];

  private constructor(
    private readonly server: Server,
    private readonly privateKey: CryptoKey,
    readonly otherKey: CryptoKey,
    readonly baseUrl: string,
  ) {}

  static async start(): Promise<FakeNexus> {
    const pair = await generateKeyPair('ES256');
    const otherKey = (await generateKeyPair('ES256')).privateKey;
    const jwk = { ...(await exportJWK(pair.publicKey)), kid: KID, alg: 'ES256', use: 'sig' };
    const holder: { nexus?: FakeNexus } = {};
    const server = createServer((request, response) => {
      let raw = '';
      request.on('data', (chunk: Buffer) => (raw += chunk.toString()));
      request.on('end', () =>
        holder.nexus?.respond(request.url ?? '', request.headers, raw, response, jwk),
      );
    });
    await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
    const address = server.address();
    const port = typeof address === 'object' && address !== null ? address.port : 0;
    holder.nexus = new FakeNexus(server, pair.privateKey, otherKey, `http://127.0.0.1:${port}`);
    return holder.nexus;
  }

  token(options: TokenOptions = {}): Promise<string> {
    return new SignJWT({ scope: options.scope ?? 'openid offline_access nexus.sync' })
      .setProtectedHeader({ alg: 'ES256', typ: options.typ ?? 'at+jwt', kid: KID })
      .setIssuer(options.issuer ?? ISSUER)
      .setAudience(options.audience ?? 'nexus-one-sync')
      .setSubject(options.sub ?? randomUUID())
      .setIssuedAt()
      .setExpirationTime(options.expiresIn ?? '15m')
      .sign(options.key ?? this.privateKey);
  }

  /** Metoda zwraca token bez oświadczenia `scope`. */
  tokenWithoutScope(): Promise<string> {
    return new SignJWT({})
      .setProtectedHeader({ alg: 'ES256', typ: 'at+jwt', kid: KID })
      .setIssuer(ISSUER)
      .setAudience('nexus-one-sync')
      .setSubject(randomUUID())
      .setExpirationTime('15m')
      .sign(this.privateKey);
  }

  close(): Promise<void> {
    return new Promise((resolve) => this.server.close(() => resolve()));
  }

  private respond(
    url: string,
    headers: Record<string, string | string[] | undefined>,
    raw: string,
    response: import('node:http').ServerResponse,
    jwk: unknown,
  ): void {
    const send = (status: number, body: unknown) => {
      response.writeHead(status, { 'content-type': 'application/json' });
      response.end(JSON.stringify(body));
    };
    if (url === '/.well-known/jwks.json') return send(200, { keys: [jwk] });
    if (url === '/oauth/token') return this.respondToken(raw, headers, response, send);
    if (url === '/oauth/revoke') {
      this.revokeCalls.push(new URLSearchParams(raw));
      response.writeHead(200);
      return void response.end();
    }
    if (url === '/oauth/userinfo') {
      return headers.authorization === 'Bearer dostep-1'
        ? send(200, { sub: 'konto', email: 'anna@nexus.test', name: 'Anna' })
        : send(401, { error: 'invalid_token' });
    }
    send(404, {});
  }

  private respondToken(
    raw: string,
    headers: Record<string, string | string[] | undefined>,
    response: import('node:http').ServerResponse,
    send: (status: number, body: unknown) => void,
  ): void {
    const body = new URLSearchParams(raw);
    this.tokenCalls.push({ body, forwardedFor: headers['x-forwarded-for'] });
    const refresh = body.get('refresh_token');
    if (refresh === 'niepoprawny') return send(400, { error: 'invalid_grant' });
    if (refresh === 'tekst') {
      response.writeHead(200, { 'content-type': 'text/plain' });
      return void response.end('nie json');
    }
    // Odpowiedź z opóźnieniem: równoległe odświeżenia nakładają się w czasie.
    setTimeout(
      () =>
        send(200, {
          access_token: 'dostep-1',
          expires_in: 900,
          refresh_token: `${refresh}-nastepny`,
        }),
      50,
    );
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
