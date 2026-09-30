import { Inject, Injectable } from '@nestjs/common';
import {
  generateAuthenticationOptions,
  generateRegistrationOptions,
  verifyAuthenticationResponse,
  verifyRegistrationResponse,
  type AuthenticationResponseJSON,
  type PublicKeyCredentialCreationOptionsJSON,
  type PublicKeyCredentialRequestOptionsJSON,
  type RegistrationResponseJSON,
} from '@simplewebauthn/server';
import { and, eq } from 'drizzle-orm';
import type { Redis } from 'ioredis';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { passkeys, users } from '../database/schema.js';
import { REDIS } from '../redis/redis.module.js';
import { newId } from '../common/ids.js';
import { randomToken } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { RATE_LIMITS, RateLimiter, clientKey } from '../rate-limit/rate-limiter.js';
import { SessionService, type DeviceInfo, type TokenPair } from '../sessions/session.service.js';
import { MfaChallengeStore } from './mfa-challenge.js';

const CEREMONY_TTL_SECONDS = 300;
const MAX_PASSKEYS = 20;
const registrationKey = (userId: string) => `webauthn-registration:${userId}`;
const loginKey = (id: string) => `webauthn-login:${id}`;

const passkeyRejected = () =>
  new DomainError(
    'passkey_rejected',
    401,
    'Unauthorized',
    'Klucz dostępu nie został zweryfikowany',
  );
const ceremonyExpired = () =>
  new DomainError(
    'webauthn_ceremony_expired',
    400,
    'Bad Request',
    'Operacja klucza dostępu wygasła — zacznij od nowa',
  );

export interface PasskeySummary {
  id: string;
  name: string;
  backupEligible: boolean;
  backupState: boolean;
  createdAt: string;
  lastUsedAt: string | null;
}

/**
 * Passkeys (WebAuthn Level 3): rejestracja w koncie, logowanie bez hasła kluczem wykrywalnym
 * i passkey jako drugi składnik po haśle. Wymagana weryfikacja użytkownika (UV) — sam klucz
 * z weryfikacją PIN/biometrią spełnia wymaganie MFA (ASVS 5.0 V6.5).
 */
@Injectable()
export class PasskeyService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(REDIS) private readonly redis: Redis,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly sessions: SessionService,
    private readonly challenges: MfaChallengeStore,
    private readonly limiter: RateLimiter,
    private readonly audit: AuditService,
  ) {}

  async registrationOptions(userId: string): Promise<PublicKeyCredentialCreationOptionsJSON> {
    const [user] = await this.db.select().from(users).where(eq(users.id, userId));
    if (user === undefined) throw passkeyRejected();
    const existing = await this.db
      .select({ credentialId: passkeys.credentialId, transports: passkeys.transports })
      .from(passkeys)
      .where(eq(passkeys.userId, userId));
    if (existing.length >= MAX_PASSKEYS) {
      throw new DomainError(
        'passkey_limit',
        409,
        'Conflict',
        `Konto może mieć najwyżej ${MAX_PASSKEYS} kluczy dostępu`,
      );
    }
    const options = await generateRegistrationOptions({
      rpName: this.config.WEBAUTHN_RP_NAME,
      rpID: this.config.WEBAUTHN_RP_ID,
      userName: user.email,
      userDisplayName: user.displayName,
      // Uchwyt użytkownika = identyfikator konta; przy logowaniu bez hasła wskazuje konto bez podawania adresu.
      userID: new TextEncoder().encode(userId),
      attestationType: 'none',
      excludeCredentials: existing.map((row) => ({
        id: row.credentialId,
        transports: row.transports,
      })),
      authenticatorSelection: { residentKey: 'required', userVerification: 'required' },
    });
    await this.redis.set(registrationKey(userId), options.challenge, 'EX', CEREMONY_TTL_SECONDS);
    return options;
  }

  async register(
    userId: string,
    response: RegistrationResponseJSON,
    name: string,
    context: RequestContext,
  ): Promise<PasskeySummary> {
    const expectedChallenge = await this.redis.getdel(registrationKey(userId));
    if (expectedChallenge === null) throw ceremonyExpired();
    let verification;
    try {
      verification = await verifyRegistrationResponse({
        response,
        expectedChallenge,
        expectedOrigin: this.config.WEBAUTHN_ORIGINS,
        expectedRPID: this.config.WEBAUTHN_RP_ID,
        requireUserVerification: true,
      });
    } catch {
      throw passkeyRejected();
    }
    if (!verification.verified) throw passkeyRejected();
    const info = verification.registrationInfo;
    const [row] = await this.db
      .insert(passkeys)
      .values({
        id: newId(),
        userId,
        credentialId: info.credential.id,
        publicKey: Buffer.from(info.credential.publicKey),
        signCount: info.credential.counter,
        transports: info.credential.transports ?? [],
        backupEligible: info.credentialDeviceType === 'multiDevice',
        backupState: info.credentialBackedUp,
        aaguid: info.aaguid,
        name,
      })
      .onConflictDoNothing({ target: passkeys.credentialId })
      .returning();
    if (row === undefined) {
      throw new DomainError(
        'passkey_exists',
        409,
        'Conflict',
        'Ten klucz dostępu jest już zarejestrowany',
      );
    }
    await this.audit.record('passkey.registered', userId, context, { passkeyId: row.id });
    return summary(row);
  }

  async list(userId: string): Promise<PasskeySummary[]> {
    const rows = await this.db
      .select()
      .from(passkeys)
      .where(eq(passkeys.userId, userId))
      .orderBy(passkeys.createdAt);
    return rows.map(summary);
  }

  async rename(userId: string, id: string, name: string): Promise<void> {
    const updated = await this.db
      .update(passkeys)
      .set({ name })
      .where(and(eq(passkeys.id, id), eq(passkeys.userId, userId)))
      .returning({ id: passkeys.id });
    if (updated.length === 0) throw notFound();
  }

  async remove(userId: string, id: string, context: RequestContext): Promise<void> {
    const removed = await this.db
      .delete(passkeys)
      .where(and(eq(passkeys.id, id), eq(passkeys.userId, userId)))
      .returning({ id: passkeys.id });
    if (removed.length === 0) throw notFound();
    await this.audit.record('passkey.removed', userId, context, { passkeyId: id });
  }

  /** Logowanie bez hasła: wyzwanie bez listy kluczy — przeglądarka proponuje klucze wykrywalne. */
  async loginOptions(
    context: RequestContext,
  ): Promise<{ ceremonyId: string; options: PublicKeyCredentialRequestOptionsJSON }> {
    await this.limiter.consume(RATE_LIMITS.login, clientKey(context));
    const options = await generateAuthenticationOptions({
      rpID: this.config.WEBAUTHN_RP_ID,
      userVerification: 'required',
    });
    const ceremonyId = randomToken();
    await this.redis.set(loginKey(ceremonyId), options.challenge, 'EX', CEREMONY_TTL_SECONDS);
    return { ceremonyId, options };
  }

  async login(
    ceremonyId: string,
    response: AuthenticationResponseJSON,
    device: DeviceInfo,
    context: RequestContext,
  ): Promise<TokenPair> {
    const expectedChallenge = await this.redis.getdel(loginKey(ceremonyId));
    if (expectedChallenge === null) throw ceremonyExpired();
    const userId = await this.verifyAssertion(response, expectedChallenge, undefined, context);
    const [user] = await this.db
      .select({ status: users.status, emailVerifiedAt: users.emailVerifiedAt })
      .from(users)
      .where(eq(users.id, userId));
    if (user?.status !== 'active' || user.emailVerifiedAt === null) throw passkeyRejected();
    return this.sessions.create(userId, ['passkey'], device, context);
  }

  /** Passkey jako drugi składnik po haśle: wyzwanie zapisane w stanie wyzwania MFA. */
  async mfaOptions(challengeId: string): Promise<PublicKeyCredentialRequestOptionsJSON> {
    const challenge = await this.challenges.get(challengeId);
    if (!challenge.methods.includes('passkey')) throw passkeyRejected();
    const credentials = await this.db
      .select({ credentialId: passkeys.credentialId, transports: passkeys.transports })
      .from(passkeys)
      .where(eq(passkeys.userId, challenge.userId));
    const options = await generateAuthenticationOptions({
      rpID: this.config.WEBAUTHN_RP_ID,
      userVerification: 'required',
      allowCredentials: credentials.map((row) => ({
        id: row.credentialId,
        transports: row.transports,
      })),
    });
    await this.challenges.update(challengeId, { webauthnChallenge: options.challenge });
    return options;
  }

  async completeMfa(
    challengeId: string,
    response: AuthenticationResponseJSON,
    context: RequestContext,
  ): Promise<TokenPair> {
    await this.limiter.consume(RATE_LIMITS.mfa, challengeId);
    const challenge = await this.challenges.get(challengeId);
    if (challenge.webauthnChallenge === undefined) throw ceremonyExpired();
    try {
      await this.verifyAssertion(response, challenge.webauthnChallenge, challenge.userId, context);
    } catch (error) {
      await this.challenges.fail(challengeId);
      await this.audit.record('login.mfa_failed', challenge.userId, context, {
        method: 'passkey',
      });
      throw error;
    }
    const consumed = await this.challenges.consume(challengeId);
    return this.sessions.create(
      consumed.userId,
      [consumed.firstFactor, 'passkey'],
      consumed.device,
      context,
    );
  }

  /**
   * Weryfikuje asercję i aktualizuje licznik podpisów. Licznik, który nie rośnie (a nie jest zerem),
   * oznacza sklonowany klucz — asercja jest odrzucana (biblioteka zgłasza błąd).
   */
  private async verifyAssertion(
    response: AuthenticationResponseJSON,
    expectedChallenge: string,
    expectedUserId: string | undefined,
    context: RequestContext,
  ): Promise<string> {
    const [credential] = await this.db
      .select()
      .from(passkeys)
      .where(eq(passkeys.credentialId, response.id));
    if (
      credential === undefined ||
      (expectedUserId !== undefined && credential.userId !== expectedUserId)
    ) {
      await this.audit.record('login.failed', expectedUserId ?? null, context, {
        reason: 'unknown_passkey',
      });
      throw passkeyRejected();
    }
    let verification;
    try {
      verification = await verifyAuthenticationResponse({
        response,
        expectedChallenge,
        expectedOrigin: this.config.WEBAUTHN_ORIGINS,
        expectedRPID: this.config.WEBAUTHN_RP_ID,
        requireUserVerification: true,
        credential: {
          id: credential.credentialId,
          publicKey: new Uint8Array(credential.publicKey),
          counter: credential.signCount,
          transports: credential.transports as never,
        },
      });
    } catch {
      throw passkeyRejected();
    }
    if (!verification.verified) throw passkeyRejected();
    await this.db
      .update(passkeys)
      .set({
        signCount: verification.authenticationInfo.newCounter,
        backupState: verification.authenticationInfo.credentialBackedUp,
        lastUsedAt: new Date(),
      })
      .where(eq(passkeys.id, credential.id));
    return credential.userId;
  }
}

const notFound = () =>
  new DomainError('passkey_not_found', 404, 'Not Found', 'Nie znaleziono klucza dostępu');

function summary(row: typeof passkeys.$inferSelect): PasskeySummary {
  return {
    id: row.id,
    name: row.name,
    backupEligible: row.backupEligible,
    backupState: row.backupState,
    createdAt: row.createdAt.toISOString(),
    lastUsedAt: row.lastUsedAt?.toISOString() ?? null,
  };
}
