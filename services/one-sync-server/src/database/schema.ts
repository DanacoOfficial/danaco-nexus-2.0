// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/database/schema.ts
// Responsibility:   Implements schema.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  bigint,
  boolean,
  customType,
  index,
  integer,
  pgTable,
  primaryKey,
  text,
  timestamp,
  uuid,
} from 'drizzle-orm/pg-core';

const bytea = customType<{ data: Buffer; driverData: Buffer }>({ dataType: () => 'bytea' });

/** Tabela przechowuje stan synchronizacji konta: „urodziny” magazynu, licznik wersji encji i klucz Keystore
/** (zaszyfrowany). */
export const syncAccounts = pgTable('sync_accounts', {
  userId: uuid('user_id').primaryKey(),
  storeBirthday: text('store_birthday').notNull(),
  version: bigint('version', { mode: 'number' }).notNull().default(0),
  keystoreKeyEncrypted: bytea('keystore_key_encrypted').notNull(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
});

/**
 * Tabela przechowuje encje protokołu Chromium Sync. `specifics` i `unique_position` to nieprzezroczyste bajty protobuf —
 * dla typów zaszyfrowanych (hasła) serwer nie ma klucza do ich treści.
 */
export const syncEntities = pgTable(
  'sync_entities',
  {
    userId: uuid('user_id').notNull(),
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
