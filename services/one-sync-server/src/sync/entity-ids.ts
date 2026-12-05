// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/entity-ids.ts
// Responsibility:   Implements entity-ids.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { DataTypeId, type SyncEntityMessage } from '../protocol/protocol.js';

const ID_SEPARATOR = '_';
export const ROOT_PARENT = '0';
const UUID_LOWERCASE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export const entityId = (dataTypeId: number, innerId: string) =>
  `${dataTypeId}${ID_SEPARATOR}${innerId}`;

export const NIGORI_ID = entityId(DataTypeId.NIGORI, 'google_chrome_nigori');
export const BOOKMARKS_ROOT_ID = entityId(DataTypeId.BOOKMARKS, 'google_chrome_bookmarks');

/** Część identyfikatora serwera po separatorze typu — dla zakładki to identyfikator utworzony przez klienta. */
export const clientItemId = (id: string) => id.slice(id.indexOf(ID_SEPARATOR) + 1);

/** Identyfikator encji po stronie serwera; `undefined`, gdy klient nie dał podstaw do jego wyznaczenia. */
export function serverIdFor(
  entity: SyncEntityMessage,
  dataTypeId: number,
  version: number,
): string | undefined {
  if (dataTypeId === DataTypeId.NIGORI) return NIGORI_ID;
  if (version > 0) return entity.id_string;
  if (dataTypeId === DataTypeId.BOOKMARKS) {
    // Nowa zakładka: identyfikator klienta to UUID (originator_client_item_id).
    const clientId = String(entity.id_string);
    return UUID_LOWERCASE.test(clientId) ? entityId(DataTypeId.BOOKMARKS, clientId) : undefined;
  }
  const tag = entity.client_tag_hash;
  return tag === undefined || tag === '' ? undefined : entityId(dataTypeId, tag);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
