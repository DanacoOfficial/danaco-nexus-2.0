// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/commit.ts
// Responsibility:   Implements commit.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { and, eq, inArray } from 'drizzle-orm';
import { syncEntities } from '../database/schema.js';
import {
  CommitResponseType,
  DataTypeId,
  PassphraseType,
  ProtocolError,
  defaultSpecifics,
  specificsInfo,
  type ClientToServerMessage,
  type CommitEntryResponse,
  type SpecificsInfo,
  type SyncEntityMessage,
} from '../protocol/protocol.js';
import { NIGORI_ID, serverIdFor } from './entity-ids.js';
import { buildRow } from './entity-mapping.js';
import type { EntityRow, Transaction, VersionState } from './sync-types.js';

/**
 * Typy wymagające szyfrowania end-to-end (ADR-0014, ADR-0022): serwer przyjmuje je wyłącznie
 * zaszyfrowane kluczem z frazy użytkownika (Nigori CUSTOM_PASSPHRASE) — klucza nie zna.
 */
export const SENSITIVE_TYPES: ReadonlySet<number> = new Set([
  DataTypeId.PASSWORDS,
  DataTypeId.AUTOFILL,
  DataTypeId.AUTOFILL_PROFILE,
  DataTypeId.CONTACT_INFO,
  DataTypeId.WEBAUTHN_CREDENTIAL,
  DataTypeId.WIFI_CONFIGURATION,
]);

interface CommitContext {
  readonly tx: Transaction;
  readonly userId: string;
  readonly cacheGuid: string;
  readonly clientToServerIds: Map<string, string>;
  readonly state: VersionState;
}

const entryError = (message: string): CommitEntryResponse => ({
  response_type: CommitResponseType.INVALID_MESSAGE,
  error_message: message,
});

async function nigoriPassphraseType(tx: Transaction, userId: string): Promise<number | undefined> {
  const [nigori] = await tx
    .select({ specifics: syncEntities.specifics })
    .from(syncEntities)
    .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, NIGORI_ID)));
  return nigori === undefined ? undefined : specificsInfo(nigori.specifics).passphraseType;
}

/** Funkcja zwraca odrzucenia niezależne od stanu encji na serwerze: usunięcie nieznanej encji i dane wrażliwe. */
async function earlyRejection(
  ctx: CommitContext,
  entity: SyncEntityMessage,
  info: SpecificsInfo,
): Promise<string | undefined> {
  const deleted = entity.deleted === true;
  if ((entity.version ?? 0) === 0 && deleted) return 'Usunięcie encji, której serwer nie zna';
  if (!SENSITIVE_TYPES.has(info.dataTypeId) || deleted) return undefined;
  if ((await nigoriPassphraseType(ctx.tx, ctx.userId)) !== PassphraseType.CUSTOM) {
    return 'Dane wrażliwe wymagają frazy synchronizacji (Custom Passphrase)';
  }
  return info.encrypted ? undefined : 'Dane wrażliwe muszą być zaszyfrowane po stronie klienta';
}

/** Odrzucenia wynikające z istniejącej encji: Nigori jest stałe, a fraza nie może zostać zdjęta. */
function structuralRejection(
  info: SpecificsInfo,
  current: EntityRow | undefined,
  deleted: boolean,
): string | undefined {
  if (info.dataTypeId !== DataTypeId.NIGORI) {
    return current?.permanent === true ? 'Encji stałych nie można zmieniać' : undefined;
  }
  if (current === undefined || deleted) return 'Nigori jest encją stałą';
  const previous = specificsInfo(current.specifics).passphraseType;
  // Powrót do klucza Keystore odsłoniłby dane serwerowi — wymaga pełnego resetu synchronizacji.
  return previous === PassphraseType.CUSTOM && info.passphraseType !== PassphraseType.CUSTOM
    ? 'Nie można wyłączyć frazy synchronizacji bez resetu danych'
    : undefined;
}

/**
 * Wykrywanie konfliktów: wersja klienta musi odpowiadać wersji serwera; utworzenie (wersja 0)
 * jest dozwolone tylko dla nowego identyfikatora albo w miejsce nagrobka (przywrócenie).
 */
const isConflict = (current: EntityRow | undefined, version: number) =>
  current !== undefined && current.version !== version && !(version === 0 && current.deleted);

/** Usunięcie folderu zakładek usuwa całe poddrzewo (nagrobki z nowymi wersjami). */
async function deleteChildren(
  tx: Transaction,
  userId: string,
  parentId: string,
  state: VersionState,
): Promise<void> {
  let parents = [parentId];
  while (parents.length > 0) {
    const children = await tx
      .select({ id: syncEntities.id })
      .from(syncEntities)
      .where(
        and(
          eq(syncEntities.userId, userId),
          inArray(syncEntities.parentId, parents),
          eq(syncEntities.deleted, false),
        ),
      );
    for (const child of children) {
      state.version += 1;
      await tx
        .update(syncEntities)
        .set({
          version: state.version,
          deleted: true,
          name: '',
          parentId: null,
          specifics: Buffer.from(defaultSpecifics(DataTypeId.BOOKMARKS)),
          uniquePosition: null,
        })
        .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, child.id)));
    }
    parents = children.map((child) => child.id);
  }
}

function parseSpecifics(entity: SyncEntityMessage): SpecificsInfo | string {
  try {
    return specificsInfo(entity.specifics ?? new Uint8Array());
  } catch (error) {
    // Każdy błąd odczytu `specifics` to `ProtocolError` — klient dostaje opis w odpowiedzi dla encji.
    return (error as ProtocolError).message;
  }
}

async function commitEntity(
  ctx: CommitContext,
  entity: SyncEntityMessage,
): Promise<CommitEntryResponse> {
  const { tx, userId, state } = ctx;
  const info = parseSpecifics(entity);
  if (typeof info === 'string') return entryError(info);
  const early = await earlyRejection(ctx, entity, info);
  if (early !== undefined) return entryError(early);

  const version = entity.version ?? 0;
  const deleted = entity.deleted === true;
  const serverId = serverIdFor(entity, info.dataTypeId, version);
  if (serverId === undefined) return entryError('Nieprawidłowy identyfikator encji');
  const [current] = await tx
    .select()
    .from(syncEntities)
    .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, serverId)));
  const structural = structuralRejection(info, current, deleted);
  if (structural !== undefined) return entryError(structural);
  if (isConflict(current, version)) {
    return {
      response_type: CommitResponseType.CONFLICT,
      id_string: serverId,
      version: current?.version,
    };
  }

  state.version += 1;
  const row = buildRow({
    userId,
    id: serverId,
    entity,
    info,
    cacheGuid: ctx.cacheGuid,
    clientToServerIds: ctx.clientToServerIds,
    current,
    version: state.version,
  });
  await tx
    .insert(syncEntities)
    .values(row)
    .onConflictDoUpdate({ target: [syncEntities.userId, syncEntities.id], set: row });
  if (deleted && info.dataTypeId === DataTypeId.BOOKMARKS) {
    await deleteChildren(tx, userId, serverId, state);
  }
  return { response_type: CommitResponseType.SUCCESS, id_string: serverId, version: state.version };
}

/** Zatwierdza encje z komunikatu `COMMIT` po kolei; identyfikatory nadane przez serwer trafiają do rodziców kolejnych encji. */
export async function commit(
  tx: Transaction,
  userId: string,
  message: ClientToServerMessage,
  state: VersionState,
): Promise<CommitEntryResponse[]> {
  const ctx: CommitContext = {
    tx,
    userId,
    cacheGuid: message.commit?.cache_guid ?? '',
    clientToServerIds: new Map(),
    state,
  };
  const responses: CommitEntryResponse[] = [];
  for (const entity of message.commit?.entries ?? []) {
    const response = await commitEntity(ctx, entity);
    if (
      response.response_type === CommitResponseType.SUCCESS &&
      response.id_string !== entity.id_string
    ) {
      ctx.clientToServerIds.set(String(entity.id_string), response.id_string as string);
    }
    responses.push(response);
  }
  return responses;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
