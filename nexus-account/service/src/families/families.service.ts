import { Inject, Injectable } from '@nestjs/common';
import { and, eq, gt, isNull } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import {
  childSettings,
  families,
  familyInvitations,
  familyMembers,
  users,
} from '../database/schema.js';
import { newId } from '../common/ids.js';
import { randomToken, sha256 } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { MailService } from '../mail/mail.service.js';
import { APP_CONFIG, type AppConfig } from '../config/config.js';

export type FamilyRole = 'parent' | 'child';

export interface ChildSettingsInput {
  mode: 'allowlist' | 'blocklist';
  allowedSites: string[];
  blockedSites: string[];
  safeSearch: boolean;
}

/** Zaproszenie ważne 7 dni. */
const INVITATION_TTL_MS = 7 * 24 * 60 * 60 * 1000;

const notInFamily = () =>
  new DomainError('family_not_found', 404, 'Not Found', 'Konto nie należy do rodziny');
const parentOnly = () =>
  new DomainError('family_forbidden', 403, 'Forbidden', 'Tę operację może wykonać tylko rodzic');
const memberNotFound = () =>
  new DomainError('family_member_not_found', 404, 'Not Found', 'Nie znaleziono członka rodziny');

/**
 * Rodziny Nexus (profile rodzinne, ADR-0037): rodzic zaprasza członków e-mailem i ustawia zasady
 * przeglądania dzieci. Dziecko nie może samo opuścić rodziny ani zmienić swoich ustawień — usuwa je
 * wyłącznie rodzic, a rodzina zawsze zachowuje co najmniej jednego rodzica.
 */
@Injectable()
export class FamiliesService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly mail: MailService,
    private readonly audit: AuditService,
  ) {}

  async membership(userId: string): Promise<{ familyId: string; role: FamilyRole } | undefined> {
    const [row] = await this.db
      .select({ familyId: familyMembers.familyId, role: familyMembers.role })
      .from(familyMembers)
      .where(eq(familyMembers.userId, userId));
    return row;
  }

  private async requireParent(userId: string): Promise<string> {
    const member = await this.membership(userId);
    if (member === undefined) throw notInFamily();
    if (member.role !== 'parent') throw parentOnly();
    return member.familyId;
  }

  async create(userId: string, context: RequestContext) {
    if ((await this.membership(userId)) !== undefined) {
      throw new DomainError('family_exists', 409, 'Conflict', 'Konto należy już do rodziny');
    }
    const familyId = newId();
    await this.db.transaction(async (tx) => {
      await tx.insert(families).values({ id: familyId });
      await tx.insert(familyMembers).values({ familyId, userId, role: 'parent' });
    });
    await this.audit.record('family.created', userId, context, { familyId });
    return this.get(userId);
  }

  async get(userId: string) {
    const member = await this.membership(userId);
    if (member === undefined) throw notInFamily();
    const members = await this.db
      .select({
        userId: users.id,
        email: users.email,
        displayName: users.displayName,
        role: familyMembers.role,
      })
      .from(familyMembers)
      .innerJoin(users, eq(users.id, familyMembers.userId))
      .where(eq(familyMembers.familyId, member.familyId))
      .orderBy(familyMembers.role, users.displayName);
    return { id: member.familyId, role: member.role, members };
  }

  async invite(
    userId: string,
    email: string,
    role: FamilyRole,
    locale: string,
    context: RequestContext,
  ): Promise<void> {
    const familyId = await this.requireParent(userId);
    const token = randomToken(32);
    await this.db.insert(familyInvitations).values({
      tokenHash: sha256(token),
      familyId,
      email,
      role,
      invitedBy: userId,
      expiresAt: new Date(Date.now() + INVITATION_TTL_MS),
    });
    await this.mail.send(
      email,
      'family_invitation',
      locale,
      `${this.config.PORTAL_ORIGIN}/family/accept#token=${token}`,
    );
    await this.audit.record('family.invited', userId, context, { familyId, role });
  }

  /** Przyjęcie zaproszenia kontem o adresie, na który je wysłano. */
  async accept(userId: string, token: string, context: RequestContext) {
    const [user] = await this.db
      .select({ email: users.email })
      .from(users)
      .where(eq(users.id, userId));
    const [invitation] = await this.db
      .select()
      .from(familyInvitations)
      .where(
        and(
          eq(familyInvitations.tokenHash, sha256(token)),
          isNull(familyInvitations.acceptedAt),
          gt(familyInvitations.expiresAt, new Date()),
        ),
      );
    if (invitation === undefined || user === undefined || invitation.email !== user.email) {
      throw new DomainError(
        'invitation_invalid',
        400,
        'Bad Request',
        'Zaproszenie wygasło albo jest przeznaczone dla innego konta',
      );
    }
    if ((await this.membership(userId)) !== undefined) {
      throw new DomainError('family_exists', 409, 'Conflict', 'Konto należy już do rodziny');
    }
    await this.db.transaction(async (tx) => {
      await tx
        .update(familyInvitations)
        .set({ acceptedAt: new Date() })
        .where(eq(familyInvitations.tokenHash, invitation.tokenHash));
      await tx
        .insert(familyMembers)
        .values({ familyId: invitation.familyId, userId, role: invitation.role });
      if (invitation.role === 'child') {
        await tx.insert(childSettings).values({ userId }).onConflictDoNothing();
      }
    });
    await this.audit.record('family.joined', userId, context, {
      familyId: invitation.familyId,
      role: invitation.role,
    });
    return this.get(userId);
  }

  async removeMember(userId: string, memberId: string, context: RequestContext): Promise<void> {
    const familyId = await this.requireParent(userId);
    const target = await this.membership(memberId);
    if (target?.familyId !== familyId) throw memberNotFound();
    if (target.role === 'parent') {
      const parents = await this.db
        .select({ userId: familyMembers.userId })
        .from(familyMembers)
        .where(and(eq(familyMembers.familyId, familyId), eq(familyMembers.role, 'parent')));
      if (!parents.some((parent) => parent.userId !== memberId)) {
        throw new DomainError(
          'last_parent',
          409,
          'Conflict',
          'Rodzina musi mieć co najmniej jednego rodzica',
        );
      }
    }
    await this.db.transaction(async (tx) => {
      await tx.delete(familyMembers).where(eq(familyMembers.userId, memberId));
      await tx.delete(childSettings).where(eq(childSettings.userId, memberId));
    });
    await this.audit.record('family.member_removed', userId, context, { familyId, memberId });
  }

  /** Ustawienia dziecka: rodzic z tej samej rodziny albo samo dziecko (odczyt). */
  async childSettings(userId: string, childId: string) {
    const actor = await this.membership(userId);
    const child = await this.membership(childId);
    if (actor === undefined || child?.familyId !== actor.familyId || child.role !== 'child') {
      throw memberNotFound();
    }
    if (actor.role !== 'parent' && userId !== childId) throw parentOnly();
    const [settings] = await this.db
      .select()
      .from(childSettings)
      .where(eq(childSettings.userId, childId));
    return presentSettings(settings);
  }

  async setChildSettings(
    userId: string,
    childId: string,
    input: ChildSettingsInput,
    context: RequestContext,
  ) {
    const familyId = await this.requireParent(userId);
    const child = await this.membership(childId);
    if (child?.familyId !== familyId || child.role !== 'child') throw memberNotFound();
    const values = { ...input, updatedBy: userId, updatedAt: new Date() };
    await this.db
      .insert(childSettings)
      .values({ userId: childId, ...values })
      .onConflictDoUpdate({ target: childSettings.userId, set: values });
    await this.audit.record('family.child_settings_changed', userId, context, {
      familyId,
      childId,
      mode: input.mode,
    });
    return this.childSettings(userId, childId);
  }

  /** Ustawienia dziecka bez kontroli uprawnień — dla zasad przeglądarki własnego konta. */
  async settingsOf(childId: string): Promise<ChildSettingsInput> {
    const [settings] = await this.db
      .select()
      .from(childSettings)
      .where(eq(childSettings.userId, childId));
    return presentSettings(settings);
  }
}

function presentSettings(
  row: typeof childSettings.$inferSelect | undefined,
): ChildSettingsInput & { updatedAt: string | null } {
  return {
    mode: row?.mode ?? 'blocklist',
    allowedSites: row?.allowedSites ?? [],
    blockedSites: row?.blockedSites ?? [],
    safeSearch: row?.safeSearch ?? true,
    updatedAt: row?.updatedAt.toISOString() ?? null,
  };
}
