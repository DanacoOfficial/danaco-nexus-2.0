// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/get-updates.ts
// Responsibility:   Implements get-updates.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { and, asc, count, eq, gt, or } from 'drizzle-orm';
import { syncEntities } from '../database/schema.js';
import {
  DataTypeId,
  PassphraseType,
  specificsInfo,
  type ClientToServerMessage,
  type ClientToServerResponse,
  type ProgressMarker,
} from '../protocol/protocol.js';
import { InvalidSyncRequest } from './sync-errors.js';
import { toMessage } from './entity-mapping.js';
import { ensureBookmarkFolders } from './top-level-entities.js';
import type { EntityRow, Transaction, VersionState } from './sync-types.js';

export const GET_UPDATES_BATCH_SIZE = 500;

interface RequestedMarker {
  readonly empty: boolean;
  readonly version: number;
}

/** Znacznik postępu to wersja zapisana jako tekst; pusty albo nieprawidłowy znacznik oznacza pobranie od zera. */
function parseToken(marker: ProgressMarker): RequestedMarker {
  const token = marker.token === undefined ? '' : new TextDecoder().decode(marker.token);
  if (token === '') return { empty: true, version: 0 };
  const version = Number(token);
  return Number.isSafeInteger(version) && version >= 0
    ? { empty: false, version }
    : { empty: true, version: 0 };
}

function requestedMarkers(message: ClientToServerMessage): Map<number, RequestedMarker> {
  const markers = message.get_updates?.from_progress_marker ?? [];
  if (markers.length === 0) throw new InvalidSyncRequest('GetUpdates bez znaczników postępu');
  const requested = new Map<number, RequestedMarker>();
  for (const marker of markers) requested.set(marker.data_type_id ?? 0, parseToken(marker));
  const firstSync = message.store_birthday === undefined || message.store_birthday === '';
  // Kontrakt protokołu: bez „urodzin” wszystkie znaczniki muszą być puste (pierwsza synchronizacja).
  if (firstSync && [...requested.values()].some((marker) => !marker.empty)) {
    throw new InvalidSyncRequest('Niepusty znacznik postępu bez store_birthday');
  }
  return requested;
}

async function selectBatch(
  tx: Transaction,
  userId: string,
  requested: Map<number, RequestedMarker>,
): Promise<{ rows: EntityRow[]; changesRemaining: number }> {
  const conditions = [...requested].map(([dataTypeId, marker]) =>
    and(
      eq(syncEntities.dataTypeId, dataTypeId),
      gt(syncEntities.version, marker.version),
      ...(marker.empty ? [eq(syncEntities.deleted, false)] : []),
    ),
  );
  const where = and(eq(syncEntities.userId, userId), or(...conditions));
  const rows = await tx
    .select()
    .from(syncEntities)
    .where(where)
    .orderBy(asc(syncEntities.version))
    .limit(GET_UPDATES_BATCH_SIZE);
  if (rows.length < GET_UPDATES_BATCH_SIZE) return { rows, changesRemaining: 0 };
  const [total] = await tx.select({ value: count() }).from(syncEntities).where(where);
  return { rows, changesRemaining: Number(total?.value ?? 0) - rows.length };
}

/** Funkcja zwraca nowe znaczniki postępu: najwyższą zwróconą wersję każdego typu i potrzebę odesłania klucza
Keystore. */
function advanceMarkers(
  rows: readonly EntityRow[],
  requested: Map<number, RequestedMarker>,
  needEncryptionKey: boolean,
): { markers: ProgressMarker[]; sendKeys: boolean } {
  const versions = new Map([...requested].map(([type, marker]) => [type, marker.version]));
  let sendKeys = needEncryptionKey;
  for (const row of rows) {
    // Każda zwrócona encja należy do typu z żądania — znacznik dla typu już istnieje.
    versions.set(row.dataTypeId, Math.max(versions.get(row.dataTypeId) as number, row.version));
    if (row.dataTypeId === DataTypeId.NIGORI) {
      sendKeys ||= specificsInfo(row.specifics).passphraseType === PassphraseType.KEYSTORE;
    }
  }
  const markers = [...versions].map(([dataTypeId, version]) => ({
    data_type_id: dataTypeId,
    token: new TextEncoder().encode(String(version)),
  }));
  return { markers, sendKeys };
}

/** Odpowiedź na `GET_UPDATES`; `keystoreKey` jest wywoływane tylko wtedy, gdy klient potrzebuje klucza. */
export async function getUpdates(
  tx: Transaction,
  userId: string,
  message: ClientToServerMessage,
  state: VersionState,
  keystoreKey: () => Buffer,
): Promise<NonNullable<ClientToServerResponse['get_updates']>> {
  const requested = requestedMarkers(message);
  if (requested.get(DataTypeId.BOOKMARKS)?.empty === true) {
    await ensureBookmarkFolders(tx, userId, state);
  }
  const { rows, changesRemaining } = await selectBatch(tx, userId, requested);
  const { markers, sendKeys } = advanceMarkers(
    rows,
    requested,
    message.get_updates?.need_encryption_key === true,
  );
  return {
    entries: rows.map(toMessage),
    changes_remaining: changesRemaining,
    new_progress_marker: markers,
    encryption_keys: sendKeys ? [keystoreKey()] : [],
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
