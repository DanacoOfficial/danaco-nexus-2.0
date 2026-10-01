import {
  bigint,
  index,
  integer,
  pgTable,
  primaryKey,
  text,
  timestamp,
  uniqueIndex,
  uuid,
  type AnyPgColumn,
} from 'drizzle-orm/pg-core';
import { sql } from 'drizzle-orm';

const time = (name: string) => timestamp(name, { withTimezone: true });
const createdAt = time('created_at').notNull().defaultNow();

/** Drzewo plików i folderów użytkownika; `owner_id` pochodzi z tokenu Nexus Account (brak złączeń między bazami). */
export const nodes = pgTable(
  'nodes',
  {
    id: uuid('id').primaryKey(),
    ownerId: uuid('owner_id').notNull(),
    parentId: uuid('parent_id').references((): AnyPgColumn => nodes.id, { onDelete: 'cascade' }),
    name: text('name').notNull(),
    kind: text('kind', { enum: ['folder', 'file'] }).notNull(),
    currentVersionId: uuid('current_version_id'),
    size: bigint('size', { mode: 'number' }).notNull().default(0),
    contentType: text('content_type'),
    trashedAt: time('trashed_at'),
    createdAt,
    updatedAt: time('updated_at').notNull().defaultNow(),
  },
  (table) => [
    index('nodes_owner_parent').on(table.ownerId, table.parentId),
    // Nazwy unikalne w folderze wśród elementów poza koszem (jak w systemie plików).
    uniqueIndex('nodes_unique_name')
      .on(
        table.ownerId,
        sql`coalesce(${table.parentId}, '00000000-0000-0000-0000-000000000000'::uuid)`,
        table.name,
      )
      .where(sql`${table.trashedAt} is null`),
  ],
);

export const fileVersions = pgTable(
  'file_versions',
  {
    id: uuid('id').primaryKey(),
    nodeId: uuid('node_id')
      .notNull()
      .references(() => nodes.id, { onDelete: 'cascade' }),
    objectKey: text('object_key').notNull().unique(),
    size: bigint('size', { mode: 'number' }).notNull(),
    sha256: text('sha256').notNull(),
    contentType: text('content_type').notNull(),
    scanStatus: text('scan_status', { enum: ['pending', 'clean', 'infected', 'error'] })
      .notNull()
      .default('pending'),
    scanSignature: text('scan_signature'),
    /** Ustawiane, gdy wersja przestaje być bieżąca — okres przechowywania historii wg planu. */
    expiresAt: time('expires_at'),
    createdAt,
  },
  (table) => [index('file_versions_node').on(table.nodeId)],
);

export const uploads = pgTable('uploads', {
  id: uuid('id').primaryKey(),
  ownerId: uuid('owner_id').notNull(),
  parentId: uuid('parent_id'),
  targetNodeId: uuid('target_node_id'),
  name: text('name').notNull(),
  size: bigint('size', { mode: 'number' }).notNull(),
  contentType: text('content_type').notNull(),
  partSize: integer('part_size').notNull(),
  objectKey: text('object_key').notNull(),
  s3UploadId: text('s3_upload_id').notNull(),
  status: text('status', { enum: ['open', 'completing', 'completed', 'aborted'] })
    .notNull()
    .default('open'),
  expiresAt: time('expires_at').notNull(),
  createdAt,
});

export const uploadParts = pgTable(
  'upload_parts',
  {
    uploadId: uuid('upload_id')
      .notNull()
      .references(() => uploads.id, { onDelete: 'cascade' }),
    partNumber: integer('part_number').notNull(),
    etag: text('etag').notNull(),
    size: bigint('size', { mode: 'number' }).notNull(),
    sha256: text('sha256').notNull(),
  },
  (table) => [primaryKey({ columns: [table.uploadId, table.partNumber] })],
);

export const shares = pgTable(
  'shares',
  {
    id: uuid('id').primaryKey(),
    nodeId: uuid('node_id')
      .notNull()
      .references(() => nodes.id, { onDelete: 'cascade' }),
    ownerId: uuid('owner_id').notNull(),
    tokenHash: text('token_hash').notNull().unique(),
    permission: text('permission', { enum: ['view', 'download'] }).notNull(),
    passwordHash: text('password_hash'),
    expiresAt: time('expires_at'),
    revokedAt: time('revoked_at'),
    downloadCount: integer('download_count').notNull().default(0),
    failedPasswordAttempts: integer('failed_password_attempts').notNull().default(0),
    passwordLockedUntil: time('password_locked_until'),
    createdAt,
  },
  (table) => [index('shares_node').on(table.nodeId)],
);

/** Zajęte miejsce konta (suma rozmiarów wszystkich wersji) — licznik aktualizowany transakcyjnie. */
export const storageUsage = pgTable('storage_usage', {
  ownerId: uuid('owner_id').primaryKey(),
  bytes: bigint('bytes', { mode: 'number' }).notNull().default(0),
});

/** Kopie zapasowe profilu przeglądarki — pliki w ukrytym folderze konta. */
export const backups = pgTable(
  'backups',
  {
    id: uuid('id').primaryKey(),
    ownerId: uuid('owner_id').notNull(),
    deviceName: text('device_name').notNull(),
    profileName: text('profile_name').notNull(),
    nodeId: uuid('node_id')
      .notNull()
      .references(() => nodes.id, { onDelete: 'cascade' }),
    createdAt,
  },
  (table) => [index('backups_owner').on(table.ownerId, table.createdAt)],
);

/** Awatary kont Nexus Account (API wewnętrzne) — obiekt `avatars/<user>.webp` w tym samym magazynie. */
export const avatars = pgTable('avatars', {
  userId: uuid('user_id').primaryKey(),
  objectKey: text('object_key').notNull(),
  size: bigint('size', { mode: 'number' }).notNull(),
  updatedAt: time('updated_at').notNull().defaultNow(),
});
