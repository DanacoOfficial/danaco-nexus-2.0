import { Inject, Injectable } from '@nestjs/common';
import { and, desc, eq, lt } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { auditEvents } from '../database/schema.js';
import { newId } from '../common/ids.js';

/** Zdarzenia bezpieczeństwa (ASVS V16): logowania, zmiany MFA, haseł, sesji, eksport i usunięcie danych. */
export type AuditEventType =
  | 'account.registered'
  | 'account.email_verified'
  | 'account.locked'
  | 'account.deletion_requested'
  | 'account.deletion_canceled'
  | 'account.deleted'
  | 'account.exported'
  | 'login.succeeded'
  | 'login.failed'
  | 'login.mfa_failed'
  | 'password.changed'
  | 'password.reset_requested'
  | 'password.reset'
  | 'mfa.totp_enabled'
  | 'mfa.totp_disabled'
  | 'mfa.recovery_codes_generated'
  | 'mfa.recovery_code_used'
  | 'passkey.registered'
  | 'passkey.removed'
  | 'session.revoked'
  | 'refresh.reuse_detected'
  | 'sso.linked'
  | 'organization.domain_set'
  | 'organization.domain_verified'
  | 'organization.member_changed'
  | 'organization.sso_changed'
  | 'organization.browser_policies_changed'
  | 'family.created'
  | 'family.invited'
  | 'family.joined'
  | 'family.member_removed'
  | 'family.child_settings_changed'
  | 'subscription.changed';

export interface RequestContext {
  readonly ip: string | undefined;
  readonly userAgent: string | undefined;
}

@Injectable()
export class AuditService {
  constructor(@Inject(DATABASE) private readonly db: Database) {}

  async record(
    type: AuditEventType,
    userId: string | null,
    context: RequestContext,
    details: Record<string, unknown> = {},
  ): Promise<void> {
    await this.db.insert(auditEvents).values({
      id: newId(),
      userId,
      type,
      ip: context.ip ?? null,
      userAgent: context.userAgent?.slice(0, 512) ?? null,
      details,
    });
  }

  async listForUser(userId: string, limit: number, before?: Date) {
    return this.db
      .select({
        id: auditEvents.id,
        type: auditEvents.type,
        ip: auditEvents.ip,
        userAgent: auditEvents.userAgent,
        createdAt: auditEvents.createdAt,
      })
      .from(auditEvents)
      .where(
        before === undefined
          ? eq(auditEvents.userId, userId)
          : and(eq(auditEvents.userId, userId), lt(auditEvents.createdAt, before)),
      )
      .orderBy(desc(auditEvents.createdAt))
      .limit(limit);
  }
}
