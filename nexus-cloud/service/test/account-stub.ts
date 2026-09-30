import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { SignJWT, exportJWK, generateKeyPair, type JWK } from 'jose';

export const PLANS = {
  free: {
    cloudStorageBytes: 10 * 1024 * 1024,
    cloudMaxFileBytes: 6 * 1024 * 1024,
    fileVersionsRetentionDays: 30,
  },
  plus: {
    cloudStorageBytes: 200 * 1024 * 1024,
    cloudMaxFileBytes: 100 * 1024 * 1024,
    fileVersionsRetentionDays: 180,
  },
};

/**
 * Serwer testowy w roli Nexus Account: JWKS (ES256) i katalog planów. Tokeny podpisuje tym samym
 * kluczem, który publikuje — Cloud weryfikuje je dokładnie tak, jak w produkcji.
 */
export class AccountStub {
  private server: Server | undefined;
  private privateKey: CryptoKey | undefined;
  private jwk: JWK | undefined;
  issuer = '';
  plansStatus = 200;
  plansRequests = 0;

  async start(): Promise<void> {
    const { privateKey, publicKey } = await generateKeyPair('ES256');
    this.privateKey = privateKey;
    this.jwk = { ...(await exportJWK(publicKey)), kid: 'test-key', alg: 'ES256', use: 'sig' };
    this.server = createServer((request, response) => {
      if (request.url === '/.well-known/jwks.json') {
        response.setHeader('content-type', 'application/json');
        response.end(JSON.stringify({ keys: [this.jwk] }));
      } else if (request.url === '/v1/plans') {
        this.plansRequests += 1;
        response.statusCode = this.plansStatus;
        response.setHeader('content-type', 'application/json');
        response.end(
          JSON.stringify({
            items: Object.entries(PLANS).map(([id, limits]) => ({ id, name: id, limits })),
          }),
        );
      } else {
        response.statusCode = 404;
        response.end();
      }
    });
    await new Promise<void>((resolve) => this.server?.listen(0, '127.0.0.1', resolve));
    this.issuer = `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`;
  }

  token(
    userId: string,
    options: {
      plan?: string | null;
      scope?: string | null;
      audience?: string;
      expiresIn?: string;
      typ?: string;
    } = {},
  ): Promise<string> {
    const claims: Record<string, string> = {};
    if (options.scope !== null) claims.scope = options.scope ?? 'cloud';
    if (options.plan !== null) claims.plan = options.plan ?? 'free';
    return new SignJWT(claims)
      .setProtectedHeader({ alg: 'ES256', kid: 'test-key', typ: options.typ ?? 'at+jwt' })
      .setIssuer(this.issuer)
      .setAudience(options.audience ?? 'nexus')
      .setSubject(userId)
      .setIssuedAt()
      .setExpirationTime(options.expiresIn ?? '10m')
      .sign(this.privateKey as CryptoKey);
  }

  async stop(): Promise<void> {
    await new Promise<void>((resolve) => this.server?.close(() => resolve()));
  }
}
