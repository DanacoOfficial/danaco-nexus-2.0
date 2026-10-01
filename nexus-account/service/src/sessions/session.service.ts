import { Inject, Injectable } from '@nestjs/common';
import { and, desc, eq, isNull, ne } from 'drizzle-orm';
import type { Redis } from 'ioredis';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { devices, refreshTokens, sessions, subscriptions } from '../database/schema.js';
import { REDIS } from '../redis/redis.module.js';
import { newId } from '../common/ids.js';
import { randomToken, sha256 } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { revokedSessionKey } from '../tokens/auth.guard.js';
import { TokenService, USER_SCOPES, type AuthMethod, type Scope } from '../tokens/token.service.js';

export interface DeviceInfo {
  readonly name: string;
  readonly platform: string;
  readonly clientVersion?: string | undefined;
}

export interface TokenPair {
  readonly accessToken: string;
  readonly refreshToken: string;
  readonly expiresIn: number;
  readonly sessionId: string;
}

const refreshInvalid = () =>
  new DomainError(
    'invalid_refresh_token',
    401,
    'Unauthorized',
    'Refresh token nieprawidłowy lub wygasły',
  );

@Injectable()
export class SessionService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(REDIS) private readonly redis: Redis,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly tokens: TokenService,
    private readonly audit: AuditService,
  ) {}

  /** Sesja po udanym uwierzytelnieniu: urządzenie, rodzina refresh tokenów, pierwsza para tokenów. */
  async create(
    userId: string,
    authMethods: AuthMethod[],
    device: DeviceInfo,
    context: RequestContext,
  ): Promise<TokenPair> {
    const deviceId = newId();
    const sessionId = newId();
    const refreshToken = randomToken();
    await this.db.transaction(async (tx) => {
      await tx.insert(devices).values({
        id: deviceId,
        userId,
        name: device.name.slice(0, 120),
        platform: device.platform.slice(0, 40),
        clientVersion: device.clientVersion?.slice(0, 40) ?? null,
      });
      await tx.insert(sessions).values({
        id: sessionId,
        userId,
        deviceId,
        authMethods,
        ip: context.ip ?? null,
        userAgent: context.userAgent?.slice(0, 512) ?? null,
      });
      await tx.insert(refreshTokens).values({
        id: newId(),
        sessionId,
        familyId: newId(),
        tokenHash: sha256(refreshToken),
        expiresAt: new Date(Date.now() + this.config.REFRESH_TOKEN_TTL_SECONDS * 1000),
      });
    });
    await this.audit.record('login.succeeded', userId, context, { sessionId, authMethods });
    const access = await this.issueAccess(userId, sessionId, authMethods);
    return { accessToken: access.token, refreshToken, expiresIn: access.expiresIn, sessionId };
  }

  /**
   * Token dostępu dla aktywnej sesji o zawężonych zakresach (poświadczenia przeglądarki, ADR-0023).
   * Zwraca `undefined`, gdy sesja nie istnieje lub została zakończona.
   */
  async accessTokenForSession(sessionId: string, scopes: readonly Scope[]) {
    const [session] = await this.db
      .select({
        userId: sessions.userId,
        authMethods: sessions.authMethods,
        revokedAt: sessions.revokedAt,
      })
      .from(sessions)
      .where(eq(sessions.id, sessionId));
    if (session === undefined || session.revokedAt !== null) return undefined;
    const [subscription] = await this.db
      .select({ plan: subscriptions.plan })
      .from(subscriptions)
      .where(eq(subscriptions.userId, session.userId));
    await this.db
      .update(sessions)
      .set({ lastSeenAt: new Date() })
      .where(eq(sessions.id, sessionId));
    return this.tokens.issueAccessToken({
      userId: session.userId,
      sessionId,
      scopes,
      plan: subscription?.plan ?? 'free',
      authMethods: session.authMethods as AuthMethod[],
    });
  }

  private async issueAccess(userId: string, sessionId: string, authMethods: readonly AuthMethod[]) {
    const [subscription] = await this.db
      .select({ plan: subscriptions.plan })
      .from(subscriptions)
      .where(eq(subscriptions.userId, userId));
    return this.tokens.issueAccessToken({
      userId,
      sessionId,
      scopes: USER_SCOPES,
      plan: subscription?.plan ?? 'free',
      authMethods,
    });
  }

  /**
   * Rotacja refresh tokenu. Ponowne użycie już zużytego tokenu oznacza wyciek — unieważniamy całą sesję
   * (atakujący i ofiara tracą dostęp; ofiara loguje się ponownie), zgodnie z OAuth 2.1 §4.3.1.
   */
  async refresh(refreshToken: string, context: RequestContext): Promise<TokenPair> {
    const outcome = await this.db.transaction(async (tx) => {
      const [current] = await tx
        .select({ token: refreshTokens, session: sessions })
        .from(refreshTokens)
        .innerJoin(sessions, eq(sessions.id, refreshTokens.sessionId))
        .where(eq(refreshTokens.tokenHash, sha256(refreshToken)))
        .for('update');
      if (current === undefined) return { kind: 'invalid' as const };
      const { token, session } = current;
      if (token.usedAt !== null) {
        await tx.update(sessions).set({ revokedAt: new Date() }).where(eq(sessions.id, session.id));
        return { kind: 'reuse' as const, userId: session.userId, sessionId: session.id };
      }
      if (session.revokedAt !== null || token.expiresAt.getTime() <= Date.now())
        return { kind: 'invalid' as const };
      const next = randomToken();
      const nextId = newId();
      await tx
        .update(refreshTokens)
        .set({ usedAt: new Date(), replacedBy: nextId })
        .where(eq(refreshTokens.id, token.id));
      await tx.insert(refreshTokens).values({
        id: nextId,
        sessionId: session.id,
        familyId: token.familyId,
        tokenHash: sha256(next),
        expiresAt: new Date(Date.now() + this.config.REFRESH_TOKEN_TTL_SECONDS * 1000),
      });
      await tx.update(sessions).set({ lastSeenAt: new Date() }).where(eq(sessions.id, session.id));
      if (session.deviceId !== null)
        await tx
          .update(devices)
          .set({ lastSeenAt: new Date() })
          .where(eq(devices.id, session.deviceId));
      return { kind: 'rotated' as const, session, refreshToken: next };
    });
    if (outcome.kind === 'invalid') throw refreshInvalid();
    if (outcome.kind === 'reuse') {
      await this.markRevoked(outcome.sessionId);
      await this.audit.record('refresh.reuse_detected', outcome.userId, context, {
        sessionId: outcome.sessionId,
      });
      throw new DomainError(
        'refresh_token_reused',
        401,
        'Unauthorized',
        'Wykryto ponowne użycie refresh tokenu — sesja została zakończona',
      );
    }
    const access = await this.issueAccess(
      outcome.session.userId,
      outcome.session.id,
      outcome.session.authMethods as AuthMethod[],
    );
    return {
      accessToken: access.token,
      refreshToken: outcome.refreshToken,
      expiresIn: access.expiresIn,
      sessionId: outcome.session.id,
    };
  }

  async list(userId: string, currentSessionId: string) {
    const rows = await this.db
      .select({ session: sessions, device: devices })
      .from(sessions)
      .leftJoin(devices, eq(devices.id, sessions.deviceId))
      .where(and(eq(sessions.userId, userId), isNull(sessions.revokedAt)))
      .orderBy(desc(sessions.lastSeenAt));
    return rows.map(({ session, device }) => ({
      id: session.id,
      current: session.id === currentSessionId,
      authMethods: session.authMethods,
      ip: session.ip,
      userAgent: session.userAgent,
      createdAt: session.createdAt.toISOString(),
      lastSeenAt: session.lastSeenAt.toISOString(),
      device:
        device === null
          ? null
          : {
              id: device.id,
              name: device.name,
              platform: device.platform,
              clientVersion: device.clientVersion,
            },
    }));
  }

  async revoke(userId: string, sessionId: string, context: RequestContext): Promise<void> {
    const revoked = await this.db
      .update(sessions)
      .set({ revokedAt: new Date() })
      .where(
        and(eq(sessions.id, sessionId), eq(sessions.userId, userId), isNull(sessions.revokedAt)),
      )
      .returning({ id: sessions.id });
    if (revoked.length === 0)
      throw new DomainError('session_not_found', 404, 'Not Found', 'Sesja nie istnieje');
    await this.markRevoked(sessionId);
    await this.audit.record('session.revoked', userId, context, { sessionId });
  }

  /** Kończy wszystkie sesje użytkownika poza wskazaną (po zmianie hasła, wyłączeniu MFA, usunięciu konta). */
  async revokeAll(
    userId: string,
    exceptSessionId: string | null,
    context: RequestContext,
  ): Promise<number> {
    const condition =
      exceptSessionId === null
        ? and(eq(sessions.userId, userId), isNull(sessions.revokedAt))
        : and(
            eq(sessions.userId, userId),
            isNull(sessions.revokedAt),
            ne(sessions.id, exceptSessionId),
          );
    const revoked = await this.db
      .update(sessions)
      .set({ revokedAt: new Date() })
      .where(condition)
      .returning({ id: sessions.id });
    for (const { id } of revoked) await this.markRevoked(id);
    if (revoked.length > 0)
      await this.audit.record('session.revoked', userId, context, { count: revoked.length });
    return revoked.length;
  }

  async logout(refreshToken: string, context: RequestContext): Promise<void> {
    const [row] = await this.db
      .select({ sessionId: refreshTokens.sessionId, userId: sessions.userId })
      .from(refreshTokens)
      .innerJoin(sessions, eq(sessions.id, refreshTokens.sessionId))
      .where(eq(refreshTokens.tokenHash, sha256(refreshToken)));
    if (row === undefined) return;
    await this.db
      .update(sessions)
      .set({ revokedAt: new Date() })
      .where(eq(sessions.id, row.sessionId));
    await this.markRevoked(row.sessionId);
    await this.audit.record('session.revoked', row.userId, context, {
      sessionId: row.sessionId,
      reason: 'logout',
    });
  }

  private async markRevoked(sessionId: string): Promise<void> {
    // Znacznik żyje dłużej niż najdłuższy access token wydany dla tej sesji.
    await this.redis.set(
      revokedSessionKey(sessionId),
      '1',
      'EX',
      this.config.ACCESS_TOKEN_TTL_SECONDS + 60,
    );
  }

  async listDevices(userId: string) {
    const rows = await this.db
      .select()
      .from(devices)
      .where(eq(devices.userId, userId))
      .orderBy(desc(devices.lastSeenAt));
    return rows.map((device) => ({
      id: device.id,
      name: device.name,
      platform: device.platform,
      clientVersion: device.clientVersion,
      lastSeenAt: device.lastSeenAt.toISOString(),
      createdAt: device.createdAt.toISOString(),
    }));
  }

  async renameDevice(userId: string, deviceId: string, name: string): Promise<void> {
    const updated = await this.db
      .update(devices)
      .set({ name })
      .where(and(eq(devices.id, deviceId), eq(devices.userId, userId)))
      .returning({ id: devices.id });
    if (updated.length === 0)
      throw new DomainError('device_not_found', 404, 'Not Found', 'Urządzenie nie istnieje');
  }

  /** Usunięcie urządzenia kończy jego sesje. */
  async removeDevice(userId: string, deviceId: string, context: RequestContext): Promise<void> {
    const deviceSessions = await this.db
      .update(sessions)
      .set({ revokedAt: new Date() })
      .where(
        and(
          eq(sessions.deviceId, deviceId),
          eq(sessions.userId, userId),
          isNull(sessions.revokedAt),
        ),
      )
      .returning({ id: sessions.id });
    for (const { id } of deviceSessions) await this.markRevoked(id);
    const removed = await this.db
      .delete(devices)
      .where(and(eq(devices.id, deviceId), eq(devices.userId, userId)))
      .returning({ id: devices.id });
    if (removed.length === 0)
      throw new DomainError('device_not_found', 404, 'Not Found', 'Urządzenie nie istnieje');
    await this.audit.record('session.revoked', userId, context, {
      deviceId,
      count: deviceSessions.length,
    });
  }
}
