import { Inject, Injectable } from '@nestjs/common';
import { and, desc, eq, gt, isNotNull, lte } from 'drizzle-orm';
import { gzipSync } from 'node:zlib';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import {
  auditEvents,
  dataExports,
  devices,
  organizationMembers,
  organizations,
  passkeys,
  sessions,
  subscriptions,
  userIdentities,
  users,
} from '../database/schema.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { MailService } from '../mail/mail.service.js';
import { RATE_LIMITS, RateLimiter } from '../rate-limit/rate-limiter.js';
import { SessionService } from '../sessions/session.service.js';

export const DELETION_GRACE_DAYS = 30;
const EXPORT_TTL_DAYS = 7;
const DAY_MS = 24 * 3600 * 1000;
const RECENT_AUTH_MS = 10 * 60 * 1000;

const iso = (value: Date | null) => value?.toISOString() ?? null;

/**
 * Prawa z RODO: eksport danych (art. 15 i 20) jako archiwum JSON w gzip oraz usunięcie konta
 * (art. 17) z 30-dniowym okresem na anulowanie. Trwałe usunięcie wykonuje zadanie cykliczne
 * `purge-deleted-accounts` (CronJob), nie żądanie użytkownika.
 */
@Injectable()
export class PrivacyService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly sessions: SessionService,
    private readonly mail: MailService,
    private readonly limiter: RateLimiter,
    private readonly audit: AuditService,
  ) {}

  /** Treść archiwum: wszystkie dane osobowe konta bez sekretów (hashe haseł, klucze, tokeny). */
  async collect(userId: string) {
    const [user] = await this.db.select().from(users).where(eq(users.id, userId));
    if (user === undefined)
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    const [subscription] = await this.db
      .select()
      .from(subscriptions)
      .where(eq(subscriptions.userId, userId));
    return {
      format: 'nexus-account-export/1',
      generatedAt: new Date().toISOString(),
      account: {
        id: user.id,
        email: user.email,
        emailVerifiedAt: iso(user.emailVerifiedAt),
        username: user.username,
        displayName: user.displayName,
        locale: user.locale,
        homeRegion: user.homeRegion,
        createdAt: iso(user.createdAt),
      },
      subscription:
        subscription === undefined
          ? null
          : {
              plan: subscription.plan,
              status: subscription.status,
              currentPeriodEnd: iso(subscription.currentPeriodEnd),
            },
      linkedIdentities: (
        await this.db.select().from(userIdentities).where(eq(userIdentities.userId, userId))
      ).map((row) => ({ provider: row.provider, email: row.email, linkedAt: iso(row.createdAt) })),
      passkeys: (await this.db.select().from(passkeys).where(eq(passkeys.userId, userId))).map(
        (row) => ({
          name: row.name,
          createdAt: iso(row.createdAt),
          lastUsedAt: iso(row.lastUsedAt),
        }),
      ),
      devices: (await this.db.select().from(devices).where(eq(devices.userId, userId))).map(
        (row) => ({
          name: row.name,
          platform: row.platform,
          clientVersion: row.clientVersion,
          lastSeenAt: iso(row.lastSeenAt),
        }),
      ),
      sessions: (await this.db.select().from(sessions).where(eq(sessions.userId, userId))).map(
        (row) => ({
          authMethods: row.authMethods,
          ip: row.ip,
          userAgent: row.userAgent,
          createdAt: iso(row.createdAt),
          lastSeenAt: iso(row.lastSeenAt),
          revokedAt: iso(row.revokedAt),
        }),
      ),
      organizations: await this.db
        .select({
          name: organizations.name,
          slug: organizations.slug,
          role: organizationMembers.role,
        })
        .from(organizationMembers)
        .innerJoin(organizations, eq(organizations.id, organizationMembers.organizationId))
        .where(eq(organizationMembers.userId, userId)),
      securityEvents: (
        await this.db
          .select()
          .from(auditEvents)
          .where(eq(auditEvents.userId, userId))
          .orderBy(desc(auditEvents.createdAt))
      ).map((row) => ({
        type: row.type,
        ip: row.ip,
        userAgent: row.userAgent,
        at: iso(row.createdAt),
      })),
    };
  }

  async requestExport(userId: string, context: RequestContext) {
    await this.limiter.consume(RATE_LIMITS.dataExport, userId);
    const data = await this.collect(userId);
    const id = newId();
    const expiresAt = new Date(Date.now() + EXPORT_TTL_DAYS * DAY_MS);
    await this.db.insert(dataExports).values({
      id,
      userId,
      status: 'ready',
      archive: gzipSync(JSON.stringify(data, null, 2)),
      expiresAt,
    });
    await this.audit.record('account.exported', userId, context, { exportId: id });
    await this.mail.send(
      data.account.email,
      'export_ready',
      data.account.locale,
      new URL('/privacy', this.config.PORTAL_ORIGIN).href,
    );
    return { id, status: 'ready' as const, expiresAt: expiresAt.toISOString() };
  }

  async listExports(userId: string) {
    const rows = await this.db
      .select({
        id: dataExports.id,
        status: dataExports.status,
        expiresAt: dataExports.expiresAt,
        createdAt: dataExports.createdAt,
      })
      .from(dataExports)
      .where(and(eq(dataExports.userId, userId), gt(dataExports.expiresAt, new Date())))
      .orderBy(desc(dataExports.createdAt));
    return rows.map((row) => ({
      id: row.id,
      status: row.status,
      expiresAt: row.expiresAt.toISOString(),
      createdAt: row.createdAt.toISOString(),
    }));
  }

  async download(userId: string, exportId: string): Promise<Buffer> {
    const [row] = await this.db
      .select({ archive: dataExports.archive })
      .from(dataExports)
      .where(
        and(
          eq(dataExports.id, exportId),
          eq(dataExports.userId, userId),
          gt(dataExports.expiresAt, new Date()),
        ),
      );
    if (row?.archive == null) {
      throw new DomainError(
        'export_not_found',
        404,
        'Not Found',
        'Archiwum wygasło lub nie istnieje',
      );
    }
    return row.archive;
  }

  /**
   * Potwierdzenie tożsamości przed usunięciem konta bez hasła (logowanie SSO, OAuth, passkey):
   * sesja musi być świeża — przejęty stary refresh token nie wystarczy do usunięcia konta.
   */
  async assertRecentSession(userId: string, sessionId: string): Promise<void> {
    const [session] = await this.db
      .select({ createdAt: sessions.createdAt })
      .from(sessions)
      .where(and(eq(sessions.id, sessionId), eq(sessions.userId, userId)));
    if (session === undefined || Date.now() - session.createdAt.getTime() > RECENT_AUTH_MS) {
      throw new DomainError(
        'reauthentication_required',
        401,
        'Unauthorized',
        'Zaloguj się ponownie, aby potwierdzić tę operację',
      );
    }
  }

  /** Zaplanowanie usunięcia: konto przechodzi w stan oczekiwania, wszystkie sesje są kończone. */
  async scheduleDeletion(userId: string, context: RequestContext): Promise<string> {
    const requestedAt = new Date();
    const [user] = await this.db
      .update(users)
      .set({ status: 'pending_deletion', deletionRequestedAt: requestedAt, updatedAt: requestedAt })
      .where(eq(users.id, userId))
      .returning({ email: users.email, locale: users.locale });
    if (user === undefined)
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    await this.sessions.revokeAll(userId, null, context);
    await this.audit.record('account.deletion_requested', userId, context);
    await this.mail.send(
      user.email,
      'deletion_scheduled',
      user.locale,
      new URL('/login', this.config.PORTAL_ORIGIN).href,
    );
    return new Date(requestedAt.getTime() + DELETION_GRACE_DAYS * DAY_MS).toISOString();
  }

  async cancelDeletion(userId: string, context: RequestContext): Promise<void> {
    const updated = await this.db
      .update(users)
      .set({ status: 'active', deletionRequestedAt: null, updatedAt: new Date() })
      .where(and(eq(users.id, userId), eq(users.status, 'pending_deletion')))
      .returning({ id: users.id });
    if (updated.length === 0) {
      throw new DomainError(
        'deletion_not_scheduled',
        409,
        'Conflict',
        'Usunięcie konta nie jest zaplanowane',
      );
    }
    await this.audit.record('account.deletion_canceled', userId, context);
  }

  /**
   * Trwałe usunięcie kont po okresie karencji. Dane zależne usuwa kaskada kluczy obcych;
   * zdarzenia audytu zostają z pustym `user_id` (rozliczalność bez danych osobowych).
   */
  async purgeDue(now = new Date()): Promise<number> {
    const due = await this.db
      .select({ id: users.id })
      .from(users)
      .where(
        and(
          eq(users.status, 'pending_deletion'),
          isNotNull(users.deletionRequestedAt),
          lte(users.deletionRequestedAt, new Date(now.getTime() - DELETION_GRACE_DAYS * DAY_MS)),
        ),
      );
    for (const { id } of due) {
      await this.db.delete(users).where(eq(users.id, id));
      await this.audit.record('account.deleted', null, { ip: undefined, userAgent: undefined });
    }
    return due.length;
  }
}
