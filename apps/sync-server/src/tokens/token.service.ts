import { Inject, Injectable } from '@nestjs/common';
import { SignJWT, createLocalJWKSet, jwtVerify, type JWK, type JWTPayload } from 'jose';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';
import { newId } from '../common/ids.js';
import { SIGNING_ALGORITHM, SigningKeyService } from './signing-keys.service.js';

export const TOKEN_AUDIENCE = 'nexus';
export type Scope = 'account' | 'sync' | 'cloud' | 'assistant';
export const USER_SCOPES: readonly Scope[] = ['account', 'sync', 'cloud', 'assistant'];
export type AuthMethod = 'pwd' | 'otp' | 'recovery' | 'passkey' | 'sso';

export interface AccessTokenClaims {
  readonly userId: string;
  readonly sessionId: string;
  readonly scopes: readonly Scope[];
  readonly plan: string;
  readonly authMethods: readonly AuthMethod[];
}

interface NexusPayload extends JWTPayload {
  sid: string;
  scope: string;
  plan: string;
  amr: string[];
  region: string;
}

export const invalidToken = () =>
  new DomainError('invalid_token', 401, 'Unauthorized', 'Token nieprawidłowy lub wygasły');

@Injectable()
export class TokenService {
  constructor(
    private readonly keys: SigningKeyService,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  async issueAccessToken(claims: AccessTokenClaims): Promise<{ token: string; expiresIn: number }> {
    const key = await this.keys.activeKey();
    const token = await new SignJWT({
      sid: claims.sessionId,
      scope: claims.scopes.join(' '),
      plan: claims.plan,
      amr: [...claims.authMethods],
      region: this.config.NEXUS_REGION,
    } satisfies Omit<NexusPayload, keyof JWTPayload>)
      .setProtectedHeader({ alg: SIGNING_ALGORITHM, kid: key.kid, typ: 'at+jwt' })
      .setIssuer(this.config.PUBLIC_URL)
      .setAudience(TOKEN_AUDIENCE)
      .setSubject(claims.userId)
      .setJti(newId())
      .setIssuedAt()
      .setExpirationTime(`${this.config.ACCESS_TOKEN_TTL_SECONDS}s`)
      .sign(key.privateKey);
    return { token, expiresIn: this.config.ACCESS_TOKEN_TTL_SECONDS };
  }

  /** Token usługowy dla wywołań wewnętrznych (np. zapis awatara w Nexus Cloud) — krótki, z jednym zakresem. */
  async issueServiceToken(userId: string, scope: string): Promise<string> {
    const key = await this.keys.activeKey();
    return new SignJWT({ scope })
      .setProtectedHeader({ alg: SIGNING_ALGORITHM, kid: key.kid, typ: 'at+jwt' })
      .setIssuer(this.config.PUBLIC_URL)
      .setAudience(`${TOKEN_AUDIENCE}-internal`)
      .setSubject(userId)
      .setIssuedAt()
      .setExpirationTime('60s')
      .sign(key.privateKey);
  }

  // Zbiór kluczy budowany raz na wersję listy z pamięci podręcznej SigningKeyService — import klucza przy
  // każdym żądaniu zajmował ok. 7% czasu CPU w teście obciążeniowym NF-7.
  private jwks?: { source: JWK[]; set: ReturnType<typeof createLocalJWKSet> };

  async verifyAccessToken(token: string): Promise<AccessTokenClaims & { expiresAt: number }> {
    const keys = await this.keys.publicJwks();
    if (this.jwks?.source !== keys) this.jwks = { source: keys, set: createLocalJWKSet({ keys }) };
    const jwks = this.jwks.set;
    try {
      const { payload } = await jwtVerify<NexusPayload>(token, jwks, {
        issuer: this.config.PUBLIC_URL,
        audience: TOKEN_AUDIENCE,
        algorithms: [SIGNING_ALGORITHM],
        typ: 'at+jwt',
      });
      return {
        userId: String(payload.sub),
        sessionId: payload.sid,
        scopes: payload.scope.split(' ') as Scope[],
        plan: payload.plan,
        authMethods: payload.amr as AuthMethod[],
        expiresAt: Number(payload.exp),
      };
    } catch {
      throw invalidToken();
    }
  }
}
