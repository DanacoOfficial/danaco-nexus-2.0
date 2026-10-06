import { Inject, Injectable } from '@nestjs/common';
import { eq } from 'drizzle-orm';
import { z } from 'zod';
import { DATABASE, type Database } from '../database/database.module.js';
import {
  organizationBrowserPolicies,
  organizationMembers,
  organizations,
} from '../database/schema.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { OrganizationsService } from '../organizations/organizations.service.js';
import { FamiliesService, type ChildSettingsInput } from './families.service.js';

/** Wzorzec adresu zasad URLBlocklist/URLAllowlist Chromium (np. `example.com`, `https://*.school.pl/`). */
export const sitePattern = z
  .string()
  .trim()
  .min(1)
  .max(2048)
  .regex(/^\S+$/, 'wzorzec adresu bez spacji');
const siteList = z.array(sitePattern).max(1000);
const extensionId = z.string().regex(/^[a-p]{32}$/, 'identyfikator rozszerzenia');

/**
 * Zasady przeglądarki ustawiane przez organizację — podzbiór zasad Chromium o nazwach 1:1
 * (https://chromeenterprise.google/policies/), stosowany przez przeglądarkę bez tłumaczenia.
 */
export const organizationPolicies = z.strictObject({
  URLBlocklist: siteList.optional(),
  URLAllowlist: siteList.optional(),
  /** 0 — dostępny, 1 — wyłączony, 2 — wymuszony. */
  IncognitoModeAvailability: z.union([z.literal(0), z.literal(1), z.literal(2)]).optional(),
  PasswordManagerEnabled: z.boolean().optional(),
  ExtensionInstallBlocklist: z
    .array(z.union([extensionId, z.literal('*')]))
    .max(1000)
    .optional(),
  /** `<id>;<adres manifestu aktualizacji>` */
  ExtensionInstallForcelist: z
    .array(z.string().regex(/^[a-p]{32};https:\/\/\S+$/, 'id;adres aktualizacji'))
    .max(100)
    .optional(),
  ForceGoogleSafeSearch: z.boolean().optional(),
  /** 0 — logowanie wyłączone, 1 — dozwolone, 2 — wymuszone. */
  BrowserSignin: z.union([z.literal(0), z.literal(1), z.literal(2)]).optional(),
});
export type OrganizationPolicies = z.infer<typeof organizationPolicies>;

export type ProfileKind = 'personal' | 'business' | 'family';

/** Strony wewnętrzne dostępne dla dziecka także w trybie „tylko dozwolone”. */
const CHILD_INTERNAL_PAGES = ['chrome://nexus-newtab', 'chrome://newtab'];

/** Zasady Chromium profilu dziecka z ustawień rodzica. */
export function childPolicies(settings: ChildSettingsInput): Record<string, unknown> {
  const policies: Record<string, unknown> = {
    IncognitoModeAvailability: 1,
    BrowserGuestModeEnabled: false,
    ForceGoogleSafeSearch: settings.safeSearch,
    ForceYouTubeRestrict: settings.safeSearch ? 1 : 0,
  };
  if (settings.mode === 'allowlist') {
    policies['URLBlocklist'] = ['*'];
    policies['URLAllowlist'] = [...CHILD_INTERNAL_PAGES, ...settings.allowedSites];
  } else {
    policies['URLBlocklist'] = settings.blockedSites;
  }
  return policies;
}

/**
 * Rodzaj profilu i zasady przeglądarki konta (ADR-0037). Członkostwo w organizacji ma pierwszeństwo
 * przed rodziną: konto firmowe dziecka podlega zasadom organizacji.
 */
@Injectable()
export class ProfilePolicyService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly families: FamiliesService,
    private readonly organizations: OrganizationsService,
    private readonly audit: AuditService,
  ) {}

  async forUser(userId: string): Promise<{
    kind: ProfileKind;
    organization: { id: string; name: string } | null;
    policies: Record<string, unknown>;
  }> {
    const [organization] = await this.db
      .select({
        id: organizations.id,
        name: organizations.name,
        policies: organizationBrowserPolicies.policies,
      })
      .from(organizationMembers)
      .innerJoin(organizations, eq(organizations.id, organizationMembers.organizationId))
      .leftJoin(
        organizationBrowserPolicies,
        eq(organizationBrowserPolicies.organizationId, organizations.id),
      )
      .where(eq(organizationMembers.userId, userId))
      .orderBy(organizations.name)
      .limit(1);
    if (organization !== undefined) {
      return {
        kind: 'business',
        organization: { id: organization.id, name: organization.name },
        policies: (organization.policies ?? {}) as Record<string, unknown>,
      };
    }
    const member = await this.families.membership(userId);
    if (member?.role === 'child') {
      return {
        kind: 'family',
        organization: null,
        policies: childPolicies(await this.families.settingsOf(userId)),
      };
    }
    return { kind: 'personal', organization: null, policies: {} };
  }

  async organizationPolicies(userId: string, organizationId: string) {
    await this.requireAdmin(userId, organizationId);
    const [row] = await this.db
      .select({ policies: organizationBrowserPolicies.policies })
      .from(organizationBrowserPolicies)
      .where(eq(organizationBrowserPolicies.organizationId, organizationId));
    return organizationPolicies.parse(row?.policies ?? {});
  }

  async setOrganizationPolicies(
    userId: string,
    organizationId: string,
    policies: OrganizationPolicies,
    context: RequestContext,
  ) {
    await this.requireAdmin(userId, organizationId);
    const values = { policies, updatedBy: userId, updatedAt: new Date() };
    await this.db
      .insert(organizationBrowserPolicies)
      .values({ organizationId, ...values })
      .onConflictDoUpdate({ target: organizationBrowserPolicies.organizationId, set: values });
    await this.audit.record('organization.browser_policies_changed', userId, context, {
      organizationId,
      policies: Object.keys(policies),
    });
    return policies;
  }

  private async requireAdmin(userId: string, organizationId: string): Promise<void> {
    if ((await this.organizations.role(userId, organizationId)) === 'member') {
      throw new DomainError(
        'organization_forbidden',
        403,
        'Forbidden',
        'Brak uprawnień w organizacji',
      );
    }
  }
}
