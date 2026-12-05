// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/entity-mapping.ts
// Responsibility:   Implements entity-mapping.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { syncEntities } from '../database/schema.js';
import {
  DataTypeId,
  defaultSpecifics,
  type SpecificsInfo,
  type SyncEntityMessage,
} from '../protocol/protocol.js';
import { ROOT_PARENT, clientItemId } from './entity-ids.js';
import type { EntityRow } from './sync-types.js';

type EntityInsert = typeof syncEntities.$inferInsert;

export interface RowSource {
  readonly userId: string;
  readonly id: string;
  readonly entity: SyncEntityMessage;
  readonly info: SpecificsInfo;
  readonly cacheGuid: string;
  readonly clientToServerIds: ReadonlyMap<string, string>;
  readonly current: EntityRow | undefined;
  readonly version: number;
}

const optionalBytes = (value: Uint8Array | undefined) =>
  value === undefined ? null : Buffer.from(value);

function baseColumns(source: RowSource) {
  const { userId, id, info, current, version, entity } = source;
  return {
    userId,
    id,
    dataTypeId: info.dataTypeId,
    version,
    deleted: entity.deleted === true,
    encrypted: info.encrypted,
    permanent: current?.permanent ?? false,
    serverTag: current?.serverTag ?? null,
  };
}

function tombstoneRow(source: RowSource): EntityInsert {
  const { entity, current, info } = source;
  return {
    ...baseColumns(source),
    name: '',
    parentId: null,
    folder: false,
    clientTagHash: entity.client_tag_hash ?? current?.clientTagHash ?? null,
    originatorCacheGuid: null,
    originatorClientItemId: null,
    ctime: null,
    mtime: null,
    specifics: Buffer.from(defaultSpecifics(info.dataTypeId)),
    uniquePosition: null,
    collaboration: optionalBytes(entity.collaboration),
  };
}

function nigoriRow(source: RowSource): EntityInsert {
  return {
    ...baseColumns(source),
    name: 'Nigori',
    parentId: ROOT_PARENT,
    folder: true,
    permanent: true,
    serverTag: 'google_chrome_nigori',
    // `specifics` jest obecne — bez niego specificsInfo odrzuciło encję wcześniej.
    specifics: Buffer.from(source.entity.specifics as Uint8Array),
  };
}

function contentColumns(source: RowSource) {
  const { entity } = source;
  return {
    ...baseColumns(source),
    name: entity.name ?? entity.non_unique_name ?? '',
    folder: entity.folder === true,
    ctime: entity.ctime ?? null,
    mtime: entity.mtime ?? null,
    specifics: Buffer.from(entity.specifics as Uint8Array),
    collaboration: optionalBytes(entity.collaboration),
  };
}

function bookmarkRow(source: RowSource): EntityInsert {
  const { entity, current, cacheGuid, clientToServerIds, id } = source;
  const requestedParent = entity.parent_id_string ?? '';
  // Zakładka: dane pochodzenia są niezmienne po utworzeniu; przywrócenie z nagrobka zaczyna je od nowa.
  const fresh = current === undefined || current.deleted;
  return {
    ...contentColumns(source),
    parentId: clientToServerIds.get(requestedParent) ?? requestedParent,
    clientTagHash: fresh ? (entity.client_tag_hash ?? null) : current.clientTagHash,
    originatorCacheGuid: fresh ? cacheGuid : current.originatorCacheGuid,
    originatorClientItemId: fresh ? clientItemId(id) : current.originatorClientItemId,
    uniquePosition: optionalBytes(entity.unique_position),
  };
}

function plainRow(source: RowSource): EntityInsert {
  const { entity, current } = source;
  return {
    ...contentColumns(source),
    parentId: null,
    // Tag klienta jest niezmienny — aktualizacja bez tagu nie może go wymazać.
    clientTagHash: entity.client_tag_hash ?? current?.clientTagHash ?? null,
    originatorCacheGuid: null,
    originatorClientItemId: null,
    uniquePosition: null,
  };
}

/** Wiersz tabeli encji dla zatwierdzanej encji: nagrobek, Nigori, zakładka albo pozostały typ. */
export function buildRow(source: RowSource): EntityInsert {
  if (source.entity.deleted === true) return tombstoneRow(source);
  if (source.info.dataTypeId === DataTypeId.NIGORI) return nigoriRow(source);
  return source.info.dataTypeId === DataTypeId.BOOKMARKS ? bookmarkRow(source) : plainRow(source);
}

const withoutNulls = <T extends object>(source: T) =>
  Object.fromEntries(Object.entries(source).filter(([, value]) => value !== null)) as {
    [K in keyof T]?: NonNullable<T[K]>;
  };

export function toMessage(row: EntityRow): SyncEntityMessage {
  const message: SyncEntityMessage = {
    id_string: row.id,
    version: row.version,
    name: row.name,
    deleted: row.deleted,
    folder: row.folder,
    specifics: row.specifics,
    ...withoutNulls({
      client_tag_hash: row.clientTagHash,
      originator_cache_guid: row.originatorCacheGuid,
      originator_client_item_id: row.originatorClientItemId,
      ctime: row.ctime,
      mtime: row.mtime,
      unique_position: row.uniquePosition,
      collaboration: row.collaboration,
    }),
  };
  if (row.permanent || (row.dataTypeId === DataTypeId.BOOKMARKS && !row.deleted)) {
    // Zakładki i encje stałe zawsze mają rodzica (zapisywanego przy tworzeniu).
    message.parent_id_string = row.parentId as string;
  }
  if (row.permanent && row.serverTag !== null) message.server_defined_unique_tag = row.serverTag;
  return message;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
