import { Inject, Injectable } from '@nestjs/common';
import { eq } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { browserCredentials, users } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { randomToken, sha256 } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import type { RequestContext } from '../audit/audit.service.js';
import { SessionService, type DeviceInfo } from '../sessions/session.service.js';
import type { AccessTokenClaims, Scope } from '../tokens/token.service.js';

/**
 * Zakresy OAuth, o które prosi silnik tokenów Chromium, zmapowane na zakresy Nexus. Zakres spoza
 * mapy jest pomijany; żądanie bez żadnego znanego zakresu kończy się `invalid_scope`.
 */
const SCOPE_MAP: Record<string, Scope> = {
  'https://www.googleapis.com/auth/chromesync': 'sync',
  'https://www.googleapis.com/auth/userinfo.email': 'account',
  'https://www.googleapis.com/auth/userinfo.profile': 'account',
  openid: 'account',
  email: 'account',
  profile: 'account',
  sync: 'sync',
  account: 'account',
  cloud: 'cloud',
  assistant: 'assistant',
};

/** Błąd w formacie punktu tokenów OAuth 2.0 (RFC 6749 §5.2) — tego oczekuje klient Chromium. */
export class OAuthTokenError extends Error {
  constructor(
    readonly error:
      'invalid_grant' | 'invalid_scope' | 'unsupported_grant_type' | 'invalid_request',
    readonly status = 400,
  ) {
    super(error);
  }
}

export interface BrowserCredential {
  credential: string;
  accountId: string;
  email: string;
  sessionId: string;
}

@Injectable()
export class BrowserCredentialsService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly sessions: SessionService,
  ) {}

  /** Wydanie poświadczenia dla nowej sesji urządzenia (logowanie w przeglądarce po zalogowaniu w portalu). */
  async issue(
    auth: AccessTokenClaims,
    device: DeviceInfo,
    context: RequestContext,
  ): Promise<BrowserCredential> {
    const [user] = await this.db
      .select({ email: users.email })
      .from(users)
      .where(eq(users.id, auth.userId));
    if (user === undefined)
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    const { sessionId } = await this.sessions.create(
      auth.userId,
      [...auth.authMethods],
      device,
      context,
    );
    const credential = randomToken(48);
    await this.db
      .insert(browserCredentials)
      .values({ id: newId(), sessionId, tokenHash: sha256(credential) });
    return { credential, accountId: auth.userId, email: user.email, sessionId };
  }

  async exchange(
    grantType: string | undefined,
    credential: string | undefined,
    scope: string | undefined,
  ) {
    if (grantType !== 'refresh_token') throw new OAuthTokenError('unsupported_grant_type');
    if (credential === undefined || credential === '') throw new OAuthTokenError('invalid_request');
    const scopes = [
      ...new Set(
        (scope ?? '')
          .split(' ')
          .map((value) => SCOPE_MAP[value])
          .filter((value): value is Scope => value !== undefined),
      ),
    ];
    if (scopes.length === 0) throw new OAuthTokenError('invalid_scope');
    const [row] = await this.db
      .update(browserCredentials)
      .set({ lastUsedAt: new Date() })
      .where(eq(browserCredentials.tokenHash, sha256(credential)))
      .returning({ sessionId: browserCredentials.sessionId });
    const access =
      row === undefined
        ? undefined
        : await this.sessions.accessTokenForSession(row.sessionId, scopes);
    if (access === undefined) throw new OAuthTokenError('invalid_grant');
    return {
      access_token: access.token,
      expires_in: access.expiresIn,
      token_type: 'Bearer' as const,
      scope: scopes.join(' '),
    };
  }

  /** Profil w formacie `oauth2/v1/userinfo` — pobiera go `AccountFetcherService` przeglądarki. */
  async userInfo(userId: string) {
    const [user] = await this.db
      .select({
        id: users.id,
        email: users.email,
        displayName: users.displayName,
        locale: users.locale,
        verified: users.emailVerifiedAt,
      })
      .from(users)
      .where(eq(users.id, userId));
    if (user === undefined)
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    return {
      id: user.id,
      email: user.email,
      verified_email: user.verified !== null,
      name: user.displayName,
      given_name: user.displayName,
      locale: user.locale,
      hd: '',
    };
  }
}
