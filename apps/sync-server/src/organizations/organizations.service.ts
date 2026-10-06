import { Inject, Injectable } from '@nestjs/common';
import { and, eq, isNotNull } from 'drizzle-orm';
import { resolveTxt } from 'node:dns/promises';
import { DATABASE, type Database } from '../database/database.module.js';
import { organizationMembers, organizations, ssoConnections, users } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { FIELD_CIPHER, FieldCipher, randomToken } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';

export type OrganizationRole = 'owner' | 'admin' | 'member';

/** Rozwiązywanie rekordów TXT — osobny dostawca, aby testy nie zależały od publicznego DNS. */
@Injectable()
export class DnsTxtResolver {
  resolve(name: string): Promise<string[][]> {
    return resolveTxt(name);
  }
}

export interface OidcConnectionSettings {
  protocol: 'oidc';
  issuer: string;
  clientId: string;
  clientSecret: string;
}
export interface SamlConnectionSettings {
  protocol: 'saml';
  entryPoint: string;
  idpIssuer: string;
  /** Certyfikat podpisu IdP (PEM, bez nagłówków lub z nimi). */
  idpCert: string;
}
export type ConnectionSettings = OidcConnectionSettings | SamlConnectionSettings;

export const VERIFICATION_RECORD_PREFIX = '_nexus-verification';
const settingsContext = (connectionId: string) => `sso:${connectionId}`;
const notFound = () =>
  new DomainError('organization_not_found', 404, 'Not Found', 'Nie znaleziono organizacji');
const forbidden = () =>
  new DomainError('organization_forbidden', 403, 'Forbidden', 'Brak uprawnień w organizacji');

/**
 * Organizacje (profile biznesowe): członkowie z rolami, domena potwierdzona rekordem DNS TXT
 * i połączenia SSO (OIDC, SAML 2.0). Ustawienia połączeń — w tym sekret klienta OIDC — są
 * szyfrowane kopertą AES-256-GCM związaną z identyfikatorem połączenia.
 */
@Injectable()
export class OrganizationsService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(FIELD_CIPHER) private readonly cipher: FieldCipher,
    private readonly dns: DnsTxtResolver,
    private readonly audit: AuditService,
  ) {}

  async create(userId: string, name: string, slug: string) {
    const id = newId();
    await this.db.transaction(async (tx) => {
      const inserted = await tx
        .insert(organizations)
        .values({ id, name, slug })
        .onConflictDoNothing({ target: organizations.slug })
        .returning({ id: organizations.id });
      if (inserted.length === 0) {
        throw new DomainError(
          'slug_taken',
          409,
          'Conflict',
          'Identyfikator organizacji jest zajęty',
        );
      }
      await tx.insert(organizationMembers).values({ organizationId: id, userId, role: 'owner' });
    });
    return this.get(userId, id);
  }

  async listForUser(userId: string) {
    return this.db
      .select({
        id: organizations.id,
        slug: organizations.slug,
        name: organizations.name,
        role: organizationMembers.role,
      })
      .from(organizationMembers)
      .innerJoin(organizations, eq(organizations.id, organizationMembers.organizationId))
      .where(eq(organizationMembers.userId, userId))
      .orderBy(organizations.name);
  }

  async role(userId: string, organizationId: string): Promise<OrganizationRole> {
    const [membership] = await this.db
      .select({ role: organizationMembers.role })
      .from(organizationMembers)
      .where(
        and(
          eq(organizationMembers.organizationId, organizationId),
          eq(organizationMembers.userId, userId),
        ),
      );
    if (membership === undefined) throw notFound();
    return membership.role;
  }

  private async requireAdmin(userId: string, organizationId: string): Promise<OrganizationRole> {
    const role = await this.role(userId, organizationId);
    if (role === 'member') throw forbidden();
    return role;
  }

  async get(userId: string, organizationId: string) {
    const [row] = await this.db
      .select({ organization: organizations, role: organizationMembers.role })
      .from(organizationMembers)
      .innerJoin(organizations, eq(organizations.id, organizationMembers.organizationId))
      .where(
        and(
          eq(organizationMembers.organizationId, organizationId),
          eq(organizationMembers.userId, userId),
        ),
      );
    if (row === undefined) throw notFound();
    const { organization, role } = row;
    return {
      id: organization.id,
      slug: organization.slug,
      name: organization.name,
      role,
      domain: organization.domain,
      domainVerified: organization.domainVerifiedAt !== null,
      // Token widoczny wyłącznie dla administratorów — potrzebny do założenia rekordu TXT.
      domainVerificationRecord:
        role !== 'member' &&
        organization.domain !== null &&
        organization.domainVerificationToken !== null &&
        organization.domainVerifiedAt === null
          ? {
              name: `${VERIFICATION_RECORD_PREFIX}.${organization.domain}`,
              value: `nexus-verification=${organization.domainVerificationToken}`,
            }
          : null,
    };
  }

  async setDomain(userId: string, organizationId: string, domain: string, context: RequestContext) {
    await this.requireAdmin(userId, organizationId);
    const [taken] = await this.db
      .select({ id: organizations.id })
      .from(organizations)
      .where(eq(organizations.domain, domain));
    if (taken !== undefined && taken.id !== organizationId) {
      throw new DomainError(
        'domain_taken',
        409,
        'Conflict',
        'Domena jest przypisana do innej organizacji',
      );
    }
    await this.db
      .update(organizations)
      .set({ domain, domainVerificationToken: randomToken(18), domainVerifiedAt: null })
      .where(eq(organizations.id, organizationId));
    await this.audit.record('organization.domain_set', userId, context, { organizationId, domain });
    return this.get(userId, organizationId);
  }

  async verifyDomain(userId: string, organizationId: string, context: RequestContext) {
    await this.requireAdmin(userId, organizationId);
    const [organization] = await this.db
      .select()
      .from(organizations)
      .where(eq(organizations.id, organizationId));
    if (organization?.domain == null || organization.domainVerificationToken === null) {
      throw new DomainError(
        'domain_missing',
        409,
        'Conflict',
        'Organizacja nie ma domeny do weryfikacji',
      );
    }
    const expected = `nexus-verification=${organization.domainVerificationToken}`;
    let records: string[][];
    try {
      records = await this.dns.resolve(`${VERIFICATION_RECORD_PREFIX}.${organization.domain}`);
    } catch {
      records = [];
    }
    if (!records.some((chunks) => chunks.join('') === expected)) {
      throw new DomainError(
        'domain_not_verified',
        409,
        'Conflict',
        'Nie znaleziono rekordu TXT weryfikacji domeny',
      );
    }
    await this.db
      .update(organizations)
      .set({ domainVerifiedAt: new Date() })
      .where(eq(organizations.id, organizationId));
    await this.audit.record('organization.domain_verified', userId, context, { organizationId });
    return this.get(userId, organizationId);
  }

  async members(userId: string, organizationId: string) {
    await this.role(userId, organizationId);
    return this.db
      .select({
        userId: users.id,
        email: users.email,
        displayName: users.displayName,
        role: organizationMembers.role,
      })
      .from(organizationMembers)
      .innerJoin(users, eq(users.id, organizationMembers.userId))
      .where(eq(organizationMembers.organizationId, organizationId))
      .orderBy(users.email);
  }

  /** Zmiana roli; organizacja zawsze zachowuje co najmniej jednego właściciela. */
  async setRole(
    userId: string,
    organizationId: string,
    memberId: string,
    role: OrganizationRole,
    context: RequestContext,
  ): Promise<void> {
    const actorRole = await this.requireAdmin(userId, organizationId);
    const targetRole = await this.role(memberId, organizationId);
    if ((role === 'owner' || targetRole === 'owner') && actorRole !== 'owner') throw forbidden();
    if (targetRole === 'owner' && role !== 'owner')
      await this.assertAnotherOwner(organizationId, memberId);
    await this.db
      .update(organizationMembers)
      .set({ role })
      .where(
        and(
          eq(organizationMembers.organizationId, organizationId),
          eq(organizationMembers.userId, memberId),
        ),
      );
    await this.audit.record('organization.member_changed', userId, context, {
      organizationId,
      memberId,
      role,
    });
  }

  async removeMember(
    userId: string,
    organizationId: string,
    memberId: string,
    context: RequestContext,
  ): Promise<void> {
    // Członek może opuścić organizację sam; usunięcie innej osoby wymaga roli administratora.
    const actorRole =
      memberId === userId
        ? await this.role(userId, organizationId)
        : await this.requireAdmin(userId, organizationId);
    const targetRole = await this.role(memberId, organizationId);
    if (targetRole === 'owner' && actorRole !== 'owner') throw forbidden();
    if (targetRole === 'owner') await this.assertAnotherOwner(organizationId, memberId);
    await this.db
      .delete(organizationMembers)
      .where(
        and(
          eq(organizationMembers.organizationId, organizationId),
          eq(organizationMembers.userId, memberId),
        ),
      );
    await this.audit.record('organization.member_changed', userId, context, {
      organizationId,
      memberId,
      role: null,
    });
  }

  private async assertAnotherOwner(organizationId: string, leavingOwnerId: string): Promise<void> {
    const owners = await this.db
      .select({ userId: organizationMembers.userId })
      .from(organizationMembers)
      .where(
        and(
          eq(organizationMembers.organizationId, organizationId),
          eq(organizationMembers.role, 'owner'),
        ),
      );
    if (!owners.some((owner) => owner.userId !== leavingOwnerId)) {
      throw new DomainError(
        'last_owner',
        409,
        'Conflict',
        'Organizacja musi mieć co najmniej jednego właściciela',
      );
    }
  }

  async createConnection(
    userId: string,
    organizationId: string,
    settings: ConnectionSettings,
    context: RequestContext,
  ) {
    await this.requireAdmin(userId, organizationId);
    const id = newId();
    await this.db.insert(ssoConnections).values({
      id,
      organizationId,
      protocol: settings.protocol,
      settingsEncrypted: this.cipher.encrypt(
        Buffer.from(JSON.stringify(settings)),
        settingsContext(id),
      ),
    });
    await this.audit.record('organization.sso_changed', userId, context, {
      organizationId,
      connectionId: id,
      action: 'created',
    });
    return { id, protocol: settings.protocol, enabled: true };
  }

  async listConnections(userId: string, organizationId: string) {
    await this.requireAdmin(userId, organizationId);
    const rows = await this.db
      .select({
        id: ssoConnections.id,
        protocol: ssoConnections.protocol,
        enabled: ssoConnections.enabled,
      })
      .from(ssoConnections)
      .where(eq(ssoConnections.organizationId, organizationId));
    return rows;
  }

  async setConnectionEnabled(
    userId: string,
    organizationId: string,
    connectionId: string,
    enabled: boolean,
    context: RequestContext,
  ): Promise<void> {
    await this.requireAdmin(userId, organizationId);
    const updated = await this.db
      .update(ssoConnections)
      .set({ enabled })
      .where(
        and(eq(ssoConnections.id, connectionId), eq(ssoConnections.organizationId, organizationId)),
      )
      .returning({ id: ssoConnections.id });
    if (updated.length === 0) throw notFound();
    await this.audit.record('organization.sso_changed', userId, context, {
      organizationId,
      connectionId,
      action: enabled ? 'enabled' : 'disabled',
    });
  }

  /** Aktywne połączenie z odszyfrowanymi ustawieniami i domeną organizacji (tylko potwierdzoną). */
  async activeConnection(connectionId: string) {
    const [row] = await this.db
      .select({
        id: ssoConnections.id,
        organizationId: ssoConnections.organizationId,
        enabled: ssoConnections.enabled,
        settingsEncrypted: ssoConnections.settingsEncrypted,
        domain: organizations.domain,
        domainVerifiedAt: organizations.domainVerifiedAt,
      })
      .from(ssoConnections)
      .innerJoin(organizations, eq(organizations.id, ssoConnections.organizationId))
      .where(eq(ssoConnections.id, connectionId));
    if (!row?.enabled || row.domain === null || row.domainVerifiedAt === null) {
      throw new DomainError('sso_unavailable', 404, 'Not Found', 'Logowanie SSO jest niedostępne');
    }
    const settings = JSON.parse(
      this.cipher.decrypt(row.settingsEncrypted, settingsContext(row.id)).toString(),
    ) as ConnectionSettings;
    return { id: row.id, organizationId: row.organizationId, domain: row.domain, settings };
  }

  /** Połączenie SSO dla domeny adresu (logowanie „Kontem firmowym”). */
  async connectionForDomain(domain: string): Promise<{ id: string; protocol: string } | undefined> {
    const [row] = await this.db
      .select({ id: ssoConnections.id, protocol: ssoConnections.protocol })
      .from(ssoConnections)
      .innerJoin(organizations, eq(organizations.id, ssoConnections.organizationId))
      .where(
        and(
          eq(organizations.domain, domain),
          isNotNull(organizations.domainVerifiedAt),
          eq(ssoConnections.enabled, true),
        ),
      )
      .limit(1);
    return row;
  }

  async ensureMember(organizationId: string, userId: string): Promise<void> {
    await this.db
      .insert(organizationMembers)
      .values({ organizationId, userId, role: 'member' })
      .onConflictDoNothing();
  }
}
