import { Inject, Injectable } from '@nestjs/common';
import { and, eq, gt, isNull, or } from 'drizzle-orm';
import type { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { emailTokens, passkeys, subscriptions, users } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { randomToken, sha256 } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { MailService } from '../mail/mail.service.js';
import { RATE_LIMITS, RateLimiter, clientKey } from '../rate-limit/rate-limiter.js';
import { SessionService, type DeviceInfo, type TokenPair } from '../sessions/session.service.js';
import { MfaChallengeStore, type MfaMethod } from './mfa-challenge.js';
import { PasswordService } from './password.js';
import { TotpService } from './totp.service.js';
import type { registerRequest } from './schemas.js';

const MAX_FAILED_LOGINS = 10;
const LOCK_MINUTES = 15;
const VERIFY_TTL_MS = 24 * 3600 * 1000;
const RESET_TTL_MS = 3600 * 1000;

export type LoginOutcome =
  | { mfaRequired: false; tokens: TokenPair }
  | { mfaRequired: true; challengeId: string; methods: MfaMethod[] };

const invalidCredentials = () =>
  new DomainError('invalid_credentials', 401, 'Unauthorized', 'Nieprawidłowy login lub hasło');

@Injectable()
export class AccountService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly passwords: PasswordService,
    private readonly sessions: SessionService,
    private readonly totp: TotpService,
    private readonly challenges: MfaChallengeStore,
    private readonly limiter: RateLimiter,
    private readonly audit: AuditService,
    private readonly mail: MailService,
  ) {}

  /**
   * Rejestracja. Dla zajętego adresu odpowiedź jest taka sama jak dla nowego (brak enumeracji kont),
   * a właściciel adresu dostaje link resetu hasła zamiast weryfikacji.
   */
  async register(input: z.infer<typeof registerRequest>, context: RequestContext): Promise<void> {
    await this.limiter.consume(RATE_LIMITS.register, clientKey(context));
    await this.passwords.assertNotBreached(input.password);
    if (input.username !== undefined) {
      const [taken] = await this.db
        .select({ id: users.id })
        .from(users)
        .where(eq(users.username, input.username));
      if (taken)
        throw new DomainError('username_taken', 409, 'Conflict', 'Nazwa użytkownika jest zajęta');
    }
    const [existing] = await this.db
      .select({ id: users.id, locale: users.locale })
      .from(users)
      .where(eq(users.email, input.email));
    if (existing) {
      await this.sendEmailToken(existing.id, input.email, existing.locale, 'reset_password');
      return;
    }
    const userId = newId();
    const passwordHash = await this.passwords.hash(input.password);
    await this.db.transaction(async (tx) => {
      await tx.insert(users).values({
        id: userId,
        email: input.email,
        username: input.username ?? null,
        passwordHash,
        displayName: input.displayName,
        locale: input.locale,
        homeRegion: this.config.NEXUS_REGION,
      });
      await tx.insert(subscriptions).values({ userId });
    });
    await this.audit.record('account.registered', userId, context);
    await this.sendEmailToken(userId, input.email, input.locale, 'verify_email');
  }

  private async sendEmailToken(
    userId: string,
    email: string,
    locale: string,
    purpose: 'verify_email' | 'reset_password',
  ) {
    const token = randomToken();
    await this.db.insert(emailTokens).values({
      tokenHash: sha256(token),
      userId,
      purpose,
      expiresAt: new Date(Date.now() + (purpose === 'verify_email' ? VERIFY_TTL_MS : RESET_TTL_MS)),
    });
    const path = purpose === 'verify_email' ? 'verify-email' : 'reset-password';
    await this.mail.send(
      email,
      purpose,
      locale,
      `${this.config.PORTAL_ORIGIN}/${path}#token=${token}`,
    );
  }

  private async consumeEmailToken(
    token: string,
    purpose: 'verify_email' | 'reset_password',
  ): Promise<string> {
    const [row] = await this.db
      .update(emailTokens)
      .set({ usedAt: new Date() })
      .where(
        and(
          eq(emailTokens.tokenHash, sha256(token)),
          eq(emailTokens.purpose, purpose),
          isNull(emailTokens.usedAt),
          gt(emailTokens.expiresAt, new Date()),
        ),
      )
      .returning({ userId: emailTokens.userId });
    if (row === undefined)
      throw new DomainError(
        'invalid_email_token',
        400,
        'Bad Request',
        'Link wygasł lub został już użyty',
      );
    return row.userId;
  }

  async verifyEmail(token: string, context: RequestContext): Promise<void> {
    const userId = await this.consumeEmailToken(token, 'verify_email');
    await this.db
      .update(users)
      .set({ emailVerifiedAt: new Date(), updatedAt: new Date() })
      .where(eq(users.id, userId));
    await this.audit.record('account.email_verified', userId, context);
  }

  async resendVerification(email: string, context: RequestContext): Promise<void> {
    await this.limiter.consume(RATE_LIMITS.emailSend, email.toLowerCase());
    const [user] = await this.db.select().from(users).where(eq(users.email, email));
    if (user === undefined || user.emailVerifiedAt !== null) return;
    await this.sendEmailToken(user.id, user.email, user.locale, 'verify_email');
    await this.audit.record('account.registered', user.id, context, { resend: true });
  }

  async requestPasswordReset(email: string, context: RequestContext): Promise<void> {
    await this.limiter.consume(RATE_LIMITS.emailSend, email.toLowerCase());
    const [user] = await this.db.select().from(users).where(eq(users.email, email));
    if (user === undefined) return;
    await this.sendEmailToken(user.id, user.email, user.locale, 'reset_password');
    await this.audit.record('password.reset_requested', user.id, context);
  }

  /** Reset hasła kończy wszystkie sesje (ktoś mógł znać stare hasło) i zdejmuje blokadę konta. */
  async resetPassword(token: string, password: string, context: RequestContext): Promise<void> {
    await this.passwords.assertNotBreached(password);
    const userId = await this.consumeEmailToken(token, 'reset_password');
    await this.db
      .update(users)
      .set({
        passwordHash: await this.passwords.hash(password),
        emailVerifiedAt: new Date(),
        failedLoginCount: 0,
        lockedUntil: null,
        updatedAt: new Date(),
      })
      .where(eq(users.id, userId));
    await this.sessions.revokeAll(userId, null, context);
    await this.audit.record('password.reset', userId, context);
  }

  async changePassword(
    userId: string,
    sessionId: string,
    current: string,
    next: string,
    context: RequestContext,
  ) {
    const [user] = await this.db.select().from(users).where(eq(users.id, userId));
    if (user?.passwordHash == null || !(await this.passwords.verify(user.passwordHash, current))) {
      throw invalidCredentials();
    }
    await this.passwords.assertNotBreached(next);
    await this.db
      .update(users)
      .set({ passwordHash: await this.passwords.hash(next), updatedAt: new Date() })
      .where(eq(users.id, userId));
    await this.sessions.revokeAll(userId, sessionId, context);
    await this.audit.record('password.changed', userId, context);
  }

  /** Sprawdzenie hasła dla operacji wrażliwych (wyłączenie MFA, usunięcie passkey, usunięcie konta). */
  async assertPassword(userId: string, password: string): Promise<void> {
    const [user] = await this.db
      .select({ passwordHash: users.passwordHash })
      .from(users)
      .where(eq(users.id, userId));
    if (user?.passwordHash == null || !(await this.passwords.verify(user.passwordHash, password)))
      throw invalidCredentials();
  }

  async login(
    identifier: string,
    password: string,
    device: DeviceInfo,
    context: RequestContext,
  ): Promise<LoginOutcome> {
    await this.limiter.consume(RATE_LIMITS.login, clientKey(context));
    await this.limiter.consume(RATE_LIMITS.loginPerAccount, identifier.toLowerCase());
    const [user] = await this.db
      .select()
      .from(users)
      .where(or(eq(users.email, identifier), eq(users.username, identifier.toLowerCase())));
    if (user?.passwordHash == null) {
      await this.passwords.verifyAgainstDummy(password);
      await this.audit.record('login.failed', null, context, { reason: 'unknown_identifier' });
      throw invalidCredentials();
    }
    if (user.lockedUntil !== null && user.lockedUntil.getTime() > Date.now()) {
      throw new DomainError(
        'account_locked',
        423,
        'Locked',
        'Konto czasowo zablokowane po nieudanych próbach logowania',
        {
          retryAfter: Math.ceil((user.lockedUntil.getTime() - Date.now()) / 1000),
        },
      );
    }
    if (!(await this.passwords.verify(user.passwordHash, password))) {
      await this.recordFailedLogin(user.id, user.failedLoginCount, context);
      throw invalidCredentials();
    }
    if (user.status === 'locked')
      throw new DomainError('account_disabled', 403, 'Forbidden', 'Konto wyłączone');
    if (user.emailVerifiedAt === null) {
      throw new DomainError(
        'email_not_verified',
        403,
        'Forbidden',
        'Potwierdź adres e-mail, aby się zalogować',
      );
    }
    await this.db
      .update(users)
      .set({
        failedLoginCount: 0,
        lockedUntil: null,
        ...(this.passwords.needsRehash(user.passwordHash)
          ? { passwordHash: await this.passwords.hash(password) }
          : {}),
      })
      .where(eq(users.id, user.id));
    const methods = await this.mfaMethods(user.id);
    if (methods.length > 0) {
      const challengeId = await this.challenges.create({
        userId: user.id,
        methods,
        firstFactor: 'pwd',
        device,
      });
      return { mfaRequired: true, challengeId, methods };
    }
    return {
      mfaRequired: false,
      tokens: await this.sessions.create(user.id, ['pwd'], device, context),
    };
  }

  private async recordFailedLogin(
    userId: string,
    previousFailures: number,
    context: RequestContext,
  ): Promise<void> {
    const failures = previousFailures + 1;
    const lock = failures >= MAX_FAILED_LOGINS;
    await this.db
      .update(users)
      .set(
        lock
          ? { failedLoginCount: 0, lockedUntil: new Date(Date.now() + LOCK_MINUTES * 60_000) }
          : { failedLoginCount: failures },
      )
      .where(eq(users.id, userId));
    await this.audit.record('login.failed', userId, context, {
      reason: 'invalid_password',
      failures,
    });
    if (lock) await this.audit.record('account.locked', userId, context, { minutes: LOCK_MINUTES });
  }

  async mfaMethods(userId: string): Promise<MfaMethod[]> {
    const methods: MfaMethod[] = [];
    if (await this.totp.isEnabled(userId)) methods.push('totp', 'recovery');
    const [passkey] = await this.db
      .select({ id: passkeys.id })
      .from(passkeys)
      .where(eq(passkeys.userId, userId))
      .limit(1);
    if (passkey) methods.splice(0, 0, 'passkey');
    return methods;
  }

  async completeWithTotp(
    challengeId: string,
    code: string,
    context: RequestContext,
  ): Promise<TokenPair> {
    await this.limiter.consume(RATE_LIMITS.mfa, challengeId);
    const challenge = await this.challenges.get(challengeId);
    try {
      await this.totp.verifyLogin(challenge.userId, code);
    } catch (error) {
      await this.challenges.fail(challengeId);
      await this.audit.record('login.mfa_failed', challenge.userId, context, { method: 'totp' });
      throw error;
    }
    const consumed = await this.challenges.consume(challengeId);
    return this.sessions.create(
      consumed.userId,
      [consumed.firstFactor, 'otp'],
      consumed.device,
      context,
    );
  }

  async completeWithRecoveryCode(
    challengeId: string,
    code: string,
    context: RequestContext,
  ): Promise<TokenPair> {
    await this.limiter.consume(RATE_LIMITS.mfa, challengeId);
    const challenge = await this.challenges.get(challengeId);
    let remaining: number;
    try {
      remaining = await this.totp.useRecoveryCode(challenge.userId, code);
    } catch (error) {
      await this.challenges.fail(challengeId);
      await this.audit.record('login.mfa_failed', challenge.userId, context, {
        method: 'recovery',
      });
      throw error;
    }
    await this.audit.record('mfa.recovery_code_used', challenge.userId, context, { remaining });
    const consumed = await this.challenges.consume(challengeId);
    return this.sessions.create(
      consumed.userId,
      [consumed.firstFactor, 'recovery'],
      consumed.device,
      context,
    );
  }
}
