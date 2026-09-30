import { Inject, Injectable } from '@nestjs/common';
import * as client from 'openid-client';
import { and, eq } from 'drizzle-orm';
import type { Redis } from 'ioredis';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { subscriptions, userIdentities, users } from '../database/schema.js';
import { REDIS } from '../redis/redis.module.js';
import { newId } from '../common/ids.js';
import { randomToken } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { AccountService, type LoginOutcome } from '../auth/account.service.js';
import { MfaChallengeStore } from '../auth/mfa-challenge.js';
import { RATE_LIMITS, RateLimiter } from '../rate-limit/rate-limiter.js';
import { SessionService, type DeviceInfo } from '../sessions/session.service.js';
import {
  createOAuthProviders,
  oauthFailed,
  type ExternalProfile,
  type OAuthProvider,
  type OAuthProviderId,
} from './providers.js';

export const OAUTH_PROVIDERS = Symbol('OAUTH_PROVIDERS');
export const oauthProvidersFactory = {
  provide: OAUTH_PROVIDERS,
  inject: [APP_CONFIG],
  useFactory: createOAuthProviders,
};

const STATE_TTL_SECONDS = 600;
const RESULT_TTL_SECONDS = 120;
const stateKey = (state: string) => `oauth-state:${state}`;
const resultKey = (code: string) => `oauth-result:${code}`;

interface PendingAuthorization {
  provider: OAuthProviderId;
  codeVerifier: string;
  nonce: string;
}

/**
 * Logowanie kontem zewnętrznym: kod autoryzacyjny z PKCE, `state` i `nonce` w Redis (jednorazowe),
 * wynik przekazywany portalowi jednorazowym kodem we fragmencie adresu — tokeny Nexus nie trafiają
 * do adresu URL ani historii przeglądarki.
 */
@Injectable()
export class OAuthService {
  constructor(
    @Inject(OAUTH_PROVIDERS) private readonly providers: Map<OAuthProviderId, OAuthProvider>,
    @Inject(DATABASE) private readonly db: Database,
    @Inject(REDIS) private readonly redis: Redis,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly accounts: AccountService,
    private readonly sessions: SessionService,
    private readonly challenges: MfaChallengeStore,
    private readonly limiter: RateLimiter,
    private readonly audit: AuditService,
  ) {}

  enabledProviders(): OAuthProviderId[] {
    return [...this.providers.keys()];
  }

  private provider(id: OAuthProviderId): OAuthProvider {
    const provider = this.providers.get(id);
    if (provider === undefined) {
      throw new DomainError(
        'oauth_provider_disabled',
        404,
        'Not Found',
        'Logowanie tym dostawcą jest niedostępne',
      );
    }
    return provider;
  }

  redirectUri(id: OAuthProviderId): string {
    return new URL(`/v1/auth/oauth/${id}/callback`, this.config.PUBLIC_URL).href;
  }

  async start(id: OAuthProviderId, context: RequestContext): Promise<URL> {
    const provider = this.provider(id);
    await this.limiter.consume(RATE_LIMITS.login, context.ip ?? 'unknown');
    const state = client.randomState();
    const pending: PendingAuthorization = {
      provider: id,
      codeVerifier: client.randomPKCECodeVerifier(),
      nonce: client.randomNonce(),
    };
    await this.redis.set(stateKey(state), JSON.stringify(pending), 'EX', STATE_TTL_SECONDS);
    return provider.authorizationUrl(this.redirectUri(id), { ...pending, state });
  }

  /** Powrót od dostawcy. Zwraca adres portalu z jednorazowym kodem albo z kodem błędu. */
  async callback(
    id: OAuthProviderId,
    parameters: Record<string, string>,
    context: RequestContext,
  ): Promise<URL> {
    return this.handoff(() => this.resolveUser(id, parameters, context));
  }

  /**
   * Przekazanie wyniku logowania zewnętrznego (OAuth i SSO organizacji) do portalu: jednorazowy kod
   * ważny 2 minuty albo kod błędu we fragmencie adresu `/oauth/complete`.
   */
  async handoff(resolveUserId: () => Promise<string>): Promise<URL> {
    const target = new URL('/oauth/complete', this.config.PORTAL_ORIGIN);
    try {
      const userId = await resolveUserId();
      const code = randomToken();
      await this.redis.set(resultKey(code), userId, 'EX', RESULT_TTL_SECONDS);
      target.hash = new URLSearchParams({ code }).toString();
    } catch (error) {
      const code = error instanceof DomainError ? error.code : 'oauth_failed';
      target.hash = new URLSearchParams({ error: code }).toString();
    }
    return target;
  }

  private async resolveUser(
    id: OAuthProviderId,
    parameters: Record<string, string>,
    context: RequestContext,
  ): Promise<string> {
    const provider = this.provider(id);
    const state = parameters.state ?? '';
    const raw = await this.redis.getdel(stateKey(state));
    if (raw === null) throw oauthFailed();
    const pending = JSON.parse(raw) as PendingAuthorization;
    if (pending.provider !== id) throw oauthFailed();
    const callbackUrl = new URL(this.redirectUri(id));
    for (const [name, value] of Object.entries(parameters))
      callbackUrl.searchParams.set(name, value);
    let profile: ExternalProfile;
    try {
      profile = await provider.complete(callbackUrl, { ...pending, state });
    } catch (error) {
      await this.audit.record('login.failed', null, context, { reason: 'oauth', provider: id });
      if (error instanceof DomainError) throw error;
      throw oauthFailed();
    }
    return this.findOrCreateUser(id, profile, context);
  }

  /**
   * Konto dla tożsamości zewnętrznej: istniejące powiązanie, albo powiązanie z kontem o tym samym
   * adresie wyłącznie, gdy dostawca adres potwierdził, albo nowe konto. Adres niepotwierdzony
   * i zajęty wymaga zalogowania do Nexus i powiązania z ustawień (zapobiega przejęciu konta).
   */
  private async findOrCreateUser(
    provider: OAuthProviderId,
    profile: ExternalProfile,
    context: RequestContext,
  ): Promise<string> {
    const [identity] = await this.db
      .select({ userId: userIdentities.userId })
      .from(userIdentities)
      .where(
        and(eq(userIdentities.provider, provider), eq(userIdentities.subject, profile.subject)),
      );
    if (identity !== undefined) return identity.userId;
    if (profile.email === undefined) {
      throw new DomainError(
        'oauth_email_missing',
        400,
        'Bad Request',
        'Dostawca nie udostępnił adresu e-mail',
      );
    }
    const [existing] = await this.db
      .select({ id: users.id })
      .from(users)
      .where(eq(users.email, profile.email));
    if (existing !== undefined) {
      if (!profile.emailVerified) {
        throw new DomainError(
          'oauth_link_required',
          409,
          'Conflict',
          'Konto z tym adresem istnieje — zaloguj się i powiąż dostawcę w ustawieniach',
        );
      }
      await this.link(existing.id, provider, profile, context);
      return existing.id;
    }
    const userId = newId();
    await this.db.transaction(async (tx) => {
      await tx.insert(users).values({
        id: userId,
        email: profile.email ?? '',
        emailVerifiedAt: profile.emailVerified ? new Date() : null,
        passwordHash: null,
        displayName: (profile.displayName ?? profile.email ?? '').slice(0, 80),
        homeRegion: this.config.NEXUS_REGION,
      });
      await tx.insert(subscriptions).values({ userId });
    });
    await this.audit.record('account.registered', userId, context, { provider });
    await this.link(userId, provider, profile, context);
    // Adres niepotwierdzony przez dostawcę potwierdza się linkiem Nexus przed pierwszym logowaniem.
    if (!profile.emailVerified) await this.accounts.resendVerification(profile.email, context);
    return userId;
  }

  private async link(
    userId: string,
    provider: OAuthProviderId,
    profile: ExternalProfile,
    context: RequestContext,
  ): Promise<void> {
    await this.db.insert(userIdentities).values({
      id: newId(),
      userId,
      provider,
      subject: profile.subject,
      email: profile.email ?? null,
    });
    await this.audit.record('sso.linked', userId, context, { provider });
  }

  /** Wymiana jednorazowego kodu na sesję; konto z MFA dostaje wyzwanie drugiego składnika. */
  async exchange(code: string, device: DeviceInfo, context: RequestContext): Promise<LoginOutcome> {
    const userId = await this.redis.getdel(resultKey(code));
    if (userId === null) throw oauthFailed();
    const [user] = await this.db
      .select({ status: users.status, emailVerifiedAt: users.emailVerifiedAt })
      .from(users)
      .where(eq(users.id, userId));
    if (user?.status !== 'active') {
      throw new DomainError('account_disabled', 403, 'Forbidden', 'Konto wyłączone');
    }
    if (user.emailVerifiedAt === null) {
      throw new DomainError(
        'email_not_verified',
        403,
        'Forbidden',
        'Potwierdź adres e-mail, aby się zalogować',
      );
    }
    const methods = await this.accounts.mfaMethods(userId);
    if (methods.length > 0) {
      const challengeId = await this.challenges.create({
        userId,
        methods,
        firstFactor: 'sso',
        device,
      });
      return { mfaRequired: true, challengeId, methods };
    }
    return {
      mfaRequired: false,
      tokens: await this.sessions.create(userId, ['sso'], device, context),
    };
  }
}
