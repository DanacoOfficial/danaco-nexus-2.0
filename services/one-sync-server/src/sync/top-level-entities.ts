// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/top-level-entities.ts
// Responsibility:   Implements top-level-entities.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { syncEntities } from '../database/schema.js';
import { DataTypeId, defaultSpecifics } from '../protocol/protocol.js';
import { BOOKMARKS_ROOT_ID, ROOT_PARENT, entityId } from './entity-ids.js';
import type { Transaction, VersionState } from './sync-types.js';

const PERMANENT_BOOKMARK_FOLDERS = [
  ['bookmark_bar', 'Bookmark Bar'],
  ['other_bookmarks', 'Other Bookmarks'],
  ['synced_bookmarks', 'Synced Bookmarks'],
] as const;
const TOP_LEVEL = [
  { dataTypeId: DataTypeId.BOOKMARKS, tag: 'google_chrome_bookmarks', name: 'Bookmarks' },
  { dataTypeId: DataTypeId.NIGORI, tag: 'google_chrome_nigori', name: 'Nigori' },
] as const;

/** Funkcja tworzy encje stałe przy założeniu konta i po resecie danych (korzenie Nigori i zakładek). */
export async function createTopLevel(
  tx: Transaction,
  userId: string,
  state: VersionState,
): Promise<void> {
  for (const topLevel of TOP_LEVEL) {
    state.version += 1;
    await tx.insert(syncEntities).values({
      userId,
      id: entityId(topLevel.dataTypeId, topLevel.tag),
      dataTypeId: topLevel.dataTypeId,
      version: state.version,
      parentId: ROOT_PARENT,
      name: topLevel.name,
      serverTag: topLevel.tag,
      folder: true,
      permanent: true,
      specifics: Buffer.from(defaultSpecifics(topLevel.dataTypeId)),
    });
  }
}

/** Foldery stałe zakładek powstają przy pierwszym pobraniu typu (pusty znacznik postępu). */
export async function ensureBookmarkFolders(
  tx: Transaction,
  userId: string,
  state: VersionState,
): Promise<void> {
  for (const [tag, name] of PERMANENT_BOOKMARK_FOLDERS) {
    const inserted = await tx
      .insert(syncEntities)
      .values({
        userId,
        id: entityId(DataTypeId.BOOKMARKS, tag),
        dataTypeId: DataTypeId.BOOKMARKS,
        version: state.version + 1,
        parentId: BOOKMARKS_ROOT_ID,
        name,
        serverTag: tag,
        folder: true,
        permanent: true,
        specifics: Buffer.from(defaultSpecifics(DataTypeId.BOOKMARKS)),
      })
      .onConflictDoNothing()
      .returning({ id: syncEntities.id });
    if (inserted.length > 0) state.version += 1;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
