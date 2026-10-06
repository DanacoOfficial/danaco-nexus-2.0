import { sql } from 'drizzle-orm';
import {
  bigint,
  boolean,
  customType,
  index,
  inet,
  integer,
  jsonb,
  pgTable,
  primaryKey,
  text,
  timestamp,
  uniqueIndex,
  uuid,
} from 'drizzle-orm/pg-core';

const bytea = customType<{ data: Buffer; driverData: Buffer }>({ dataType: () => 'bytea' });
const citext = customType<{ data: string }>({ dataType: () => 'citext' });
const timestamps = {
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
};
const time = (name: string) => timestamp(name, { withTimezone: true });

export const users = pgTable('users', {
  id: uuid('id').primaryKey(),
  email: citext('email').notNull().unique(),
  emailVerifiedAt: time('email_verified_at'),
  username: citext('username').unique(),
  passwordHash: text('password_hash'),
  displayName: text('display_name').notNull(),
  avatarKey: text('avatar_key'),
  locale: text('locale').notNull().default('pl'),
  homeRegion: text('home_region').notNull(),
  status: text('status', { enum: ['active', 'locked', 'pending_deletion'] })
    .notNull()
    .default('active'),
  failedLoginCount: integer('failed_login_count').notNull().default(0),
  lockedUntil: time('locked_until'),
  deletionRequestedAt: time('deletion_requested_at'),
  ...timestamps,
  updatedAt: time('updated_at').notNull().defaultNow(),
});

export const userIdentities = pgTable(
  'user_identities',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    provider: text('provider').notNull(),
    subject: text('subject').notNull(),
    email: citext('email'),
    ...timestamps,
  },
  (table) => [uniqueIndex('user_identities_provider_subject').on(table.provider, table.subject)],
);

export const emailTokens = pgTable('email_tokens', {
  tokenHash: text('token_hash').primaryKey(),
  userId: uuid('user_id')
    .notNull()
    .references(() => users.id, { onDelete: 'cascade' }),
  purpose: text('purpose', { enum: ['verify_email', 'reset_password'] }).notNull(),
  expiresAt: time('expires_at').notNull(),
  usedAt: time('used_at'),
  ...timestamps,
});

export const totpFactors = pgTable('totp_factors', {
  userId: uuid('user_id')
    .primaryKey()
    .references(() => users.id, { onDelete: 'cascade' }),
  secretEncrypted: bytea('secret_encrypted').notNull(),
  confirmedAt: time('confirmed_at'),
  lastUsedStep: bigint('last_used_step', { mode: 'number' }),
  ...timestamps,
});

export const recoveryCodes = pgTable(
  'recovery_codes',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    codeHash: text('code_hash').notNull(),
    usedAt: time('used_at'),
    ...timestamps,
  },
  (table) => [index('recovery_codes_user').on(table.userId)],
);

export const passkeys = pgTable(
  'passkeys',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    credentialId: text('credential_id').notNull().unique(),
    publicKey: bytea('public_key').notNull(),
    signCount: bigint('sign_count', { mode: 'number' }).notNull().default(0),
    transports: text('transports')
      .array()
      .notNull()
      .default(sql`'{}'::text[]`),
    backupEligible: boolean('backup_eligible').notNull(),
    backupState: boolean('backup_state').notNull(),
    aaguid: text('aaguid'),
    name: text('name').notNull(),
    lastUsedAt: time('last_used_at'),
    ...timestamps,
  },
  (table) => [index('passkeys_user').on(table.userId)],
);

export const devices = pgTable(
  'devices',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    name: text('name').notNull(),
    platform: text('platform').notNull(),
    clientVersion: text('client_version'),
    lastSeenAt: time('last_seen_at').notNull().defaultNow(),
    ...timestamps,
  },
  (table) => [index('devices_user').on(table.userId)],
);

export const sessions = pgTable(
  'sessions',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    deviceId: uuid('device_id').references(() => devices.id, { onDelete: 'set null' }),
    authMethods: text('auth_methods').array().notNull(),
    ip: inet('ip'),
    userAgent: text('user_agent'),
    lastSeenAt: time('last_seen_at').notNull().defaultNow(),
    revokedAt: time('revoked_at'),
    ...timestamps,
  },
  (table) => [index('sessions_user').on(table.userId)],
);

export const refreshTokens = pgTable(
  'refresh_tokens',
  {
    id: uuid('id').primaryKey(),
    sessionId: uuid('session_id')
      .notNull()
      .references(() => sessions.id, { onDelete: 'cascade' }),
    familyId: uuid('family_id').notNull(),
    tokenHash: text('token_hash').notNull().unique(),
    replacedBy: uuid('replaced_by'),
    expiresAt: time('expires_at').notNull(),
    usedAt: time('used_at'),
    ...timestamps,
  },
  (table) => [index('refresh_tokens_session').on(table.sessionId)],
);

/**
 * Poświadczenia przeglądarki Nexus One (ADR-0023): nierotowany token odświeżania wymieniany przez
 * silnik tokenów Chromium w punkcie `/oauth2/v4/token`. Ważny tak długo, jak sesja urządzenia.
 */
export const browserCredentials = pgTable('browser_credentials', {
  id: uuid('id').primaryKey(),
  sessionId: uuid('session_id')
    .notNull()
    .references(() => sessions.id, { onDelete: 'cascade' }),
  tokenHash: text('token_hash').notNull().unique(),
  lastUsedAt: time('last_used_at'),
  ...timestamps,
});

export const signingKeys = pgTable('signing_keys', {
  kid: text('kid').primaryKey(),
  algorithm: text('algorithm').notNull(),
  publicJwk: jsonb('public_jwk').notNull(),
  privateKeyEncrypted: bytea('private_key_encrypted').notNull(),
  activatedAt: time('activated_at').notNull(),
  retiredAt: time('retired_at'),
  ...timestamps,
});

export const auditEvents = pgTable(
  'audit_events',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id').references(() => users.id, { onDelete: 'set null' }),
    type: text('type').notNull(),
    ip: inet('ip'),
    userAgent: text('user_agent'),
    details: jsonb('details').notNull().default({}),
    ...timestamps,
  },
  (table) => [index('audit_events_user_created').on(table.userId, table.createdAt)],
);

export const subscriptions = pgTable('subscriptions', {
  userId: uuid('user_id')
    .primaryKey()
    .references(() => users.id, { onDelete: 'cascade' }),
  plan: text('plan', { enum: ['free', 'plus', 'business'] })
    .notNull()
    .default('free'),
  status: text('status', { enum: ['active', 'past_due', 'canceled'] })
    .notNull()
    .default('active'),
  providerCustomerId: text('provider_customer_id'),
  providerSubscriptionId: text('provider_subscription_id').unique(),
  currentPeriodEnd: time('current_period_end'),
  ...timestamps,
  updatedAt: time('updated_at').notNull().defaultNow(),
});

export const organizations = pgTable('organizations', {
  id: uuid('id').primaryKey(),
  slug: text('slug').notNull().unique(),
  name: text('name').notNull(),
  domain: citext('domain').unique(),
  /** Token rekordu TXT `_nexus-verification.<domena>` — domenę SSO przypisuje się po weryfikacji DNS. */
  domainVerificationToken: text('domain_verification_token'),
  domainVerifiedAt: time('domain_verified_at'),
  ...timestamps,
});

export const organizationMembers = pgTable(
  'organization_members',
  {
    organizationId: uuid('organization_id')
      .notNull()
      .references(() => organizations.id, { onDelete: 'cascade' }),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    role: text('role', { enum: ['owner', 'admin', 'member'] }).notNull(),
    ...timestamps,
  },
  (table) => [primaryKey({ columns: [table.organizationId, table.userId] })],
);

export const ssoConnections = pgTable('sso_connections', {
  id: uuid('id').primaryKey(),
  organizationId: uuid('organization_id')
    .notNull()
    .references(() => organizations.id, { onDelete: 'cascade' }),
  protocol: text('protocol', { enum: ['oidc', 'saml'] }).notNull(),
  /** OIDC: issuer, clientId, clientSecret (zaszyfrowany); SAML: entryPoint, idpCert, entityId. */
  settingsEncrypted: bytea('settings_encrypted').notNull(),
  enabled: boolean('enabled').notNull().default(true),
  ...timestamps,
});

/** Stan synchronizacji konta: „urodziny” magazynu, licznik wersji encji i klucz Keystore (zaszyfrowany). */
export const syncAccounts = pgTable('sync_accounts', {
  userId: uuid('user_id')
    .primaryKey()
    .references(() => users.id, { onDelete: 'cascade' }),
  storeBirthday: text('store_birthday').notNull(),
  version: bigint('version', { mode: 'number' }).notNull().default(0),
  keystoreKeyEncrypted: bytea('keystore_key_encrypted').notNull(),
  ...timestamps,
});

/**
 * Encje protokołu Chromium Sync. `specifics` i `unique_position` to nieprzezroczyste bajty protobuf —
 * dla typów zaszyfrowanych (hasła) serwer nie ma klucza do ich treści.
 */
export const syncEntities = pgTable(
  'sync_entities',
  {
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    id: text('id').notNull(),
    dataTypeId: integer('data_type_id').notNull(),
    version: bigint('version', { mode: 'number' }).notNull(),
    parentId: text('parent_id'),
    name: text('name').notNull().default(''),
    serverTag: text('server_tag'),
    clientTagHash: text('client_tag_hash'),
    originatorCacheGuid: text('originator_cache_guid'),
    originatorClientItemId: text('originator_client_item_id'),
    ctime: bigint('ctime', { mode: 'number' }),
    mtime: bigint('mtime', { mode: 'number' }),
    deleted: boolean('deleted').notNull().default(false),
    folder: boolean('folder').notNull().default(false),
    permanent: boolean('permanent').notNull().default(false),
    encrypted: boolean('encrypted').notNull().default(false),
    specifics: bytea('specifics').notNull(),
    uniquePosition: bytea('unique_position'),
    collaboration: bytea('collaboration'),
  },
  (table) => [
    primaryKey({ columns: [table.userId, table.id] }),
    index('sync_entities_user_type_version').on(table.userId, table.dataTypeId, table.version),
  ],
);

export const dataExports = pgTable('data_exports', {
  id: uuid('id').primaryKey(),
  userId: uuid('user_id')
    .notNull()
    .references(() => users.id, { onDelete: 'cascade' }),
  status: text('status', { enum: ['pending', 'ready', 'failed'] }).notNull(),
  archive: bytea('archive'),
  expiresAt: time('expires_at').notNull(),
  ...timestamps,
});

/** Rodziny (profile rodzinne, ADR-0037): rodzic zarządza ustawieniami przeglądania dzieci. */
export const families = pgTable('families', {
  id: uuid('id').primaryKey(),
  ...timestamps,
});

export const familyMembers = pgTable(
  'family_members',
  {
    familyId: uuid('family_id')
      .notNull()
      .references(() => families.id, { onDelete: 'cascade' }),
    /** Konto należy do co najwyżej jednej rodziny. */
    userId: uuid('user_id')
      .primaryKey()
      .references(() => users.id, { onDelete: 'cascade' }),
    role: text('role', { enum: ['parent', 'child'] }).notNull(),
    ...timestamps,
  },
  (table) => [index('family_members_family').on(table.familyId)],
);

export const familyInvitations = pgTable(
  'family_invitations',
  {
    tokenHash: text('token_hash').primaryKey(),
    familyId: uuid('family_id')
      .notNull()
      .references(() => families.id, { onDelete: 'cascade' }),
    email: citext('email').notNull(),
    role: text('role', { enum: ['parent', 'child'] }).notNull(),
    invitedBy: uuid('invited_by').references(() => users.id, { onDelete: 'set null' }),
    expiresAt: time('expires_at').notNull(),
    acceptedAt: time('accepted_at'),
    ...timestamps,
  },
  (table) => [index('family_invitations_family').on(table.familyId)],
);

/** Ustawienia przeglądania dziecka, edytowane przez rodzica; przeglądarka stosuje je jako zasady Chromium. */
export const childSettings = pgTable('child_settings', {
  userId: uuid('user_id')
    .primaryKey()
    .references(() => users.id, { onDelete: 'cascade' }),
  /** `allowlist` — tylko strony z listy dozwolonych; `blocklist` — wszystko poza listą blokowanych. */
  mode: text('mode', { enum: ['allowlist', 'blocklist'] })
    .notNull()
    .default('blocklist'),
  allowedSites: text('allowed_sites')
    .array()
    .notNull()
    .default(sql`'{}'::text[]`),
  blockedSites: text('blocked_sites')
    .array()
    .notNull()
    .default(sql`'{}'::text[]`),
  safeSearch: boolean('safe_search').notNull().default(true),
  updatedBy: uuid('updated_by').references(() => users.id, { onDelete: 'set null' }),
  updatedAt: time('updated_at').notNull().defaultNow(),
});

/** Zasady przeglądarki organizacji (profile firmowe): podzbiór zasad Chromium o nazwach 1:1. */
export const organizationBrowserPolicies = pgTable('organization_browser_policies', {
  organizationId: uuid('organization_id')
    .primaryKey()
    .references(() => organizations.id, { onDelete: 'cascade' }),
  policies: jsonb('policies').notNull().default({}),
  updatedBy: uuid('updated_by').references(() => users.id, { onDelete: 'set null' }),
  updatedAt: time('updated_at').notNull().defaultNow(),
});
