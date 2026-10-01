import { Inject, Injectable } from '@nestjs/common';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { and, asc, count, eq, gt, inArray, or } from 'drizzle-orm';
import { randomBytes } from 'node:crypto';
import { DATABASE, type Database } from '../database/database.module.js';
import { syncAccounts, syncEntities } from '../database/schema.js';
import { FIELD_CIPHER, FieldCipher, randomToken } from '../common/crypto.js';
import {
  CommitResponseType,
  DataTypeId,
  ErrorType,
  MessageContents,
  PassphraseType,
  ProtocolError,
  defaultSpecifics,
  specificsInfo,
  type ClientToServerMessage,
  type ClientToServerResponse,
  type CommitEntryResponse,
  type ProgressMarker,
  type SyncEntityMessage,
} from './protocol.js';

type Transaction = Parameters<Parameters<Database['transaction']>[0]>[0];
type EntityRow = typeof syncEntities.$inferSelect;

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

export const GET_UPDATES_BATCH_SIZE = 500;
const KEYSTORE_KEY_BYTES = 16;
const ID_SEPARATOR = '_';
const ROOT_PARENT = '0';
const PERMANENT_BOOKMARK_FOLDERS = [
  ['bookmark_bar', 'Bookmark Bar'],
  ['other_bookmarks', 'Other Bookmarks'],
  ['synced_bookmarks', 'Synced Bookmarks'],
] as const;
const TOP_LEVEL = [
  { dataTypeId: DataTypeId.BOOKMARKS, tag: 'google_chrome_bookmarks', name: 'Bookmarks' },
  { dataTypeId: DataTypeId.NIGORI, tag: 'google_chrome_nigori', name: 'Nigori' },
] as const;
const UUID_LOWERCASE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export const entityId = (dataTypeId: number, innerId: string) =>
  `${dataTypeId}${ID_SEPARATOR}${innerId}`;
const NIGORI_ID = entityId(DataTypeId.NIGORI, 'google_chrome_nigori');
const BOOKMARKS_ROOT_ID = entityId(DataTypeId.BOOKMARKS, 'google_chrome_bookmarks');

export class InvalidSyncRequest extends Error {}

const entryError = (message: string): CommitEntryResponse => ({
  response_type: CommitResponseType.INVALID_MESSAGE,
  error_message: message,
});

/**
 * Serwer protokołu Chromium Sync (ADR-0005) o semantyce `LoopbackServer` z Chromium 154
 * (`components/sync/engine/loopback_server/`), z wykrywaniem konfliktów wersji (tryb serwera
 * produkcyjnego). Wszystkie operacje konta są serializowane blokadą wiersza `sync_accounts`.
 */
@Injectable()
export class SyncService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(FIELD_CIPHER) private readonly cipher: FieldCipher,
    @Inject(APP_CONFIG) private readonly config: Pick<AppConfig, 'SYNC_POLL_INTERVAL_SECONDS'>,
  ) {}

  /** Usuwa dane Sync konta (usunięcie konta w Danaco Nexus, ADR-0042); konto bez danych — bez zmian. */
  async deleteAccount(userId: string): Promise<void> {
    await this.db.transaction(async (tx) => {
      await tx.delete(syncEntities).where(eq(syncEntities.userId, userId));
      await tx.delete(syncAccounts).where(eq(syncAccounts.userId, userId));
    });
  }

  async handle(userId: string, message: ClientToServerMessage): Promise<ClientToServerResponse> {
    return this.db.transaction(async (tx) => {
      const account = await this.lockAccount(tx, userId);
      if (
        message.store_birthday !== undefined &&
        message.store_birthday !== '' &&
        message.store_birthday !== account.storeBirthday
      ) {
        return { error_code: ErrorType.NOT_MY_BIRTHDAY, store_birthday: account.storeBirthday };
      }
      const response: ClientToServerResponse = { error_code: ErrorType.SUCCESS };
      const state = { version: account.version };
      if (message.message_contents === MessageContents.GET_UPDATES) {
        response.get_updates = await this.getUpdates(tx, userId, message, account, state);
      } else if (message.message_contents === MessageContents.COMMIT) {
        response.commit = { entryResponse: await this.commit(tx, userId, message, state) };
      } else if (message.message_contents === MessageContents.CLEAR_SERVER_DATA) {
        account.storeBirthday = await this.clear(tx, userId, state);
        response.clear_server_data = {};
      } else {
        throw new InvalidSyncRequest(
          `Nieobsługiwany rodzaj wiadomości ${message.message_contents}`,
        );
      }
      await tx
        .update(syncAccounts)
        .set({ version: state.version })
        .where(eq(syncAccounts.userId, userId));
      response.store_birthday = account.storeBirthday;
      // Bez powiadomień GCM/FCM (ADR-0041) zmiany z innych urządzeń przynosi odpytywanie w tym interwale.
      response.client_command = { set_sync_poll_interval: this.config.SYNC_POLL_INTERVAL_SECONDS };
      return response;
    });
  }

  /** Blokada konta na czas żądania; pierwsze żądanie zakłada konto i encje stałe. */
  private async lockAccount(tx: Transaction, userId: string) {
    await tx
      .insert(syncAccounts)
      .values({
        userId,
        storeBirthday: randomToken(12),
        keystoreKeyEncrypted: this.newKeystoreKey(userId),
      })
      .onConflictDoNothing();
    const [account] = await tx
      .select()
      .from(syncAccounts)
      .where(eq(syncAccounts.userId, userId))
      .for('update');
    if (account === undefined) throw new InvalidSyncRequest('Brak konta synchronizacji');
    const [existing] = await tx
      .select({ id: syncEntities.id })
      .from(syncEntities)
      .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, NIGORI_ID)));
    if (existing === undefined) {
      const state = { version: account.version };
      await this.createTopLevel(tx, userId, state);
      account.version = state.version;
      await tx
        .update(syncAccounts)
        .set({ version: state.version })
        .where(eq(syncAccounts.userId, userId));
    }
    return account;
  }

  private newKeystoreKey(userId: string): Buffer {
    return this.cipher.encrypt(randomBytes(KEYSTORE_KEY_BYTES), `sync-keystore:${userId}`);
  }

  private keystoreKey(userId: string, envelope: Buffer): Buffer {
    return this.cipher.decrypt(envelope, `sync-keystore:${userId}`);
  }

  private async createTopLevel(tx: Transaction, userId: string, state: { version: number }) {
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

  private async ensureBookmarkFolders(tx: Transaction, userId: string, state: { version: number }) {
    for (const [tag, name] of PERMANENT_BOOKMARK_FOLDERS) {
      const id = entityId(DataTypeId.BOOKMARKS, tag);
      const inserted = await tx
        .insert(syncEntities)
        .values({
          userId,
          id,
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

  private async getUpdates(
    tx: Transaction,
    userId: string,
    message: ClientToServerMessage,
    account: typeof syncAccounts.$inferSelect,
    state: { version: number },
  ): Promise<NonNullable<ClientToServerResponse['get_updates']>> {
    const markers = message.get_updates?.from_progress_marker ?? [];
    if (markers.length === 0) throw new InvalidSyncRequest('GetUpdates bez znaczników postępu');
    const requested = new Map<number, { empty: boolean; version: number }>();
    for (const marker of markers) requested.set(marker.data_type_id ?? 0, parseToken(marker));
    if (message.store_birthday === undefined || message.store_birthday === '') {
      // Kontrakt protokołu: bez „urodzin” wszystkie znaczniki muszą być puste (pierwsza synchronizacja).
      if ([...requested.values()].some((marker) => !marker.empty)) {
        throw new InvalidSyncRequest('Niepusty znacznik postępu bez store_birthday');
      }
    }
    if (requested.get(DataTypeId.BOOKMARKS)?.empty === true) {
      await this.ensureBookmarkFolders(tx, userId, state);
    }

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
    let changesRemaining = 0;
    if (rows.length === GET_UPDATES_BATCH_SIZE) {
      const [total] = await tx.select({ value: count() }).from(syncEntities).where(where);
      changesRemaining = Number(total?.value ?? 0) - rows.length;
    }

    const responseVersions = new Map(
      [...requested].map(([type, marker]) => [type, marker.version]),
    );
    let sendKeys = message.get_updates?.need_encryption_key === true;
    for (const row of rows) {
      // Każda zwrócona encja należy do typu z żądania — znacznik dla typu już istnieje.
      responseVersions.set(
        row.dataTypeId,
        Math.max(responseVersions.get(row.dataTypeId) as number, row.version),
      );
      if (row.dataTypeId === DataTypeId.NIGORI) {
        sendKeys ||= specificsInfo(row.specifics).passphraseType === PassphraseType.KEYSTORE;
      }
    }
    return {
      entries: rows.map(toMessage),
      changes_remaining: changesRemaining,
      new_progress_marker: [...responseVersions].map(([dataTypeId, version]) => ({
        data_type_id: dataTypeId,
        token: new TextEncoder().encode(String(version)),
      })),
      encryption_keys: sendKeys ? [this.keystoreKey(userId, account.keystoreKeyEncrypted)] : [],
    };
  }

  private async nigoriPassphraseType(tx: Transaction, userId: string): Promise<number | undefined> {
    const [nigori] = await tx
      .select({ specifics: syncEntities.specifics })
      .from(syncEntities)
      .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, NIGORI_ID)));
    return nigori === undefined ? undefined : specificsInfo(nigori.specifics).passphraseType;
  }

  private async commit(
    tx: Transaction,
    userId: string,
    message: ClientToServerMessage,
    state: { version: number },
  ): Promise<CommitEntryResponse[]> {
    const cacheGuid = message.commit?.cache_guid ?? '';
    const clientToServerIds = new Map<string, string>();
    const responses: CommitEntryResponse[] = [];
    for (const entity of message.commit?.entries ?? []) {
      const response = await this.commitEntity(
        tx,
        userId,
        entity,
        cacheGuid,
        clientToServerIds,
        state,
      );
      if (
        response.response_type === CommitResponseType.SUCCESS &&
        response.id_string !== entity.id_string
      ) {
        clientToServerIds.set(String(entity.id_string), response.id_string as string);
      }
      responses.push(response);
    }
    return responses;
  }

  private async commitEntity(
    tx: Transaction,
    userId: string,
    entity: SyncEntityMessage,
    cacheGuid: string,
    clientToServerIds: Map<string, string>,
    state: { version: number },
  ): Promise<CommitEntryResponse> {
    let info;
    try {
      info = specificsInfo(entity.specifics ?? new Uint8Array());
    } catch (error) {
      return entryError((error as ProtocolError).message);
    }
    const version = entity.version ?? 0;
    const deleted = entity.deleted === true;
    if (version === 0 && deleted) return entryError('Usunięcie encji, której serwer nie zna');
    const { dataTypeId } = info;

    if (SENSITIVE_TYPES.has(dataTypeId) && !deleted) {
      if ((await this.nigoriPassphraseType(tx, userId)) !== PassphraseType.CUSTOM) {
        return entryError('Dane wrażliwe wymagają frazy synchronizacji (Custom Passphrase)');
      }
      if (!info.encrypted)
        return entryError('Dane wrażliwe muszą być zaszyfrowane po stronie klienta');
    }

    const serverId = this.serverIdFor(entity, dataTypeId, version);
    if (serverId === undefined) return entryError('Nieprawidłowy identyfikator encji');
    const [current] = await tx
      .select()
      .from(syncEntities)
      .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, serverId)));

    if (dataTypeId === DataTypeId.NIGORI) {
      if (current === undefined || deleted) return entryError('Nigori jest encją stałą');
      const previous = specificsInfo(current.specifics).passphraseType;
      if (previous === PassphraseType.CUSTOM && info.passphraseType !== PassphraseType.CUSTOM) {
        // Powrót do klucza Keystore odsłoniłby dane serwerowi — wymaga pełnego resetu synchronizacji.
        return entryError('Nie można wyłączyć frazy synchronizacji bez resetu danych');
      }
    } else if (current?.permanent === true) {
      return entryError('Encji stałych nie można zmieniać');
    }

    // Wykrywanie konfliktów: wersja klienta musi odpowiadać wersji serwera; utworzenie (wersja 0)
    // jest dozwolone tylko dla nowego identyfikatora albo w miejsce nagrobka (przywrócenie).
    if (
      current !== undefined &&
      current.version !== version &&
      !(version === 0 && current.deleted)
    ) {
      return {
        response_type: CommitResponseType.CONFLICT,
        id_string: serverId,
        version: current.version,
      };
    }

    state.version += 1;
    const row = this.buildRow(
      userId,
      serverId,
      entity,
      info,
      cacheGuid,
      clientToServerIds,
      current,
      state.version,
    );
    await tx
      .insert(syncEntities)
      .values(row)
      .onConflictDoUpdate({ target: [syncEntities.userId, syncEntities.id], set: row });
    if (deleted && dataTypeId === DataTypeId.BOOKMARKS) {
      await this.deleteChildren(tx, userId, serverId, state);
    }
    return {
      response_type: CommitResponseType.SUCCESS,
      id_string: serverId,
      version: state.version,
    };
  }

  private serverIdFor(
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

  private buildRow(
    userId: string,
    id: string,
    entity: SyncEntityMessage,
    info: ReturnType<typeof specificsInfo>,
    cacheGuid: string,
    clientToServerIds: Map<string, string>,
    current: EntityRow | undefined,
    version: number,
  ): typeof syncEntities.$inferInsert {
    const deleted = entity.deleted === true;
    const base = {
      userId,
      id,
      dataTypeId: info.dataTypeId,
      version,
      deleted,
      encrypted: info.encrypted,
      permanent: current?.permanent ?? false,
      serverTag: current?.serverTag ?? null,
    };
    if (deleted) {
      return {
        ...base,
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
        collaboration:
          entity.collaboration === undefined ? null : Buffer.from(entity.collaboration),
      };
    }
    // `specifics` jest obecne — bez niego specificsInfo odrzuciło encję wcześniej.
    const specifics = Buffer.from(entity.specifics as Uint8Array);
    if (info.dataTypeId === DataTypeId.NIGORI) {
      return {
        ...base,
        name: 'Nigori',
        parentId: ROOT_PARENT,
        folder: true,
        permanent: true,
        serverTag: 'google_chrome_nigori',
        specifics,
      };
    }
    const common = {
      ...base,
      name: entity.name ?? entity.non_unique_name ?? '',
      folder: entity.folder === true,
      ctime: entity.ctime ?? null,
      mtime: entity.mtime ?? null,
      specifics,
      collaboration: entity.collaboration === undefined ? null : Buffer.from(entity.collaboration),
    };
    if (info.dataTypeId !== DataTypeId.BOOKMARKS) {
      return {
        ...common,
        parentId: null,
        // Tag klienta jest niezmienny — aktualizacja bez tagu nie może go wymazać.
        clientTagHash: entity.client_tag_hash ?? current?.clientTagHash ?? null,
        originatorCacheGuid: null,
        originatorClientItemId: null,
        uniquePosition: null,
      };
    }
    const requestedParent = entity.parent_id_string ?? '';
    const parentId = clientToServerIds.get(requestedParent) ?? requestedParent;
    // Zakładka: dane pochodzenia są niezmienne po utworzeniu; przywrócenie z nagrobka zaczyna je od nowa.
    const fresh = current === undefined || current.deleted;
    return {
      ...common,
      parentId,
      clientTagHash: fresh ? (entity.client_tag_hash ?? null) : current.clientTagHash,
      originatorCacheGuid: fresh ? cacheGuid : current.originatorCacheGuid,
      originatorClientItemId: fresh
        ? id.slice(id.indexOf(ID_SEPARATOR) + 1)
        : current.originatorClientItemId,
      uniquePosition:
        entity.unique_position === undefined ? null : Buffer.from(entity.unique_position),
    };
  }

  /** Usunięcie folderu zakładek usuwa całe poddrzewo (nagrobki z nowymi wersjami). */
  private async deleteChildren(
    tx: Transaction,
    userId: string,
    parentId: string,
    state: { version: number },
  ) {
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

  /** Reset danych synchronizacji: nowe „urodziny”, nowy klucz Keystore, encje stałe od nowa. */
  private async clear(
    tx: Transaction,
    userId: string,
    state: { version: number },
  ): Promise<string> {
    await tx.delete(syncEntities).where(eq(syncEntities.userId, userId));
    const storeBirthday = randomToken(12);
    await tx
      .update(syncAccounts)
      .set({ storeBirthday, keystoreKeyEncrypted: this.newKeystoreKey(userId) })
      .where(eq(syncAccounts.userId, userId));
    await this.createTopLevel(tx, userId, state);
    return storeBirthday;
  }
}

function parseToken(marker: ProgressMarker): { empty: boolean; version: number } {
  const token = marker.token === undefined ? '' : new TextDecoder().decode(marker.token);
  if (token === '') return { empty: true, version: 0 };
  const version = Number(token);
  return Number.isSafeInteger(version) && version >= 0
    ? { empty: false, version }
    : { empty: true, version: 0 };
}

function toMessage(row: EntityRow): SyncEntityMessage {
  const message: SyncEntityMessage = {
    id_string: row.id,
    version: row.version,
    name: row.name,
    deleted: row.deleted,
    folder: row.folder,
    specifics: row.specifics,
  };
  if (row.permanent || (row.dataTypeId === DataTypeId.BOOKMARKS && !row.deleted)) {
    // Zakładki i encje stałe zawsze mają rodzica (zapisywanego przy tworzeniu).
    message.parent_id_string = row.parentId as string;
  }
  if (row.permanent && row.serverTag !== null) message.server_defined_unique_tag = row.serverTag;
  if (row.clientTagHash !== null) message.client_tag_hash = row.clientTagHash;
  if (row.originatorCacheGuid !== null) message.originator_cache_guid = row.originatorCacheGuid;
  if (row.originatorClientItemId !== null)
    message.originator_client_item_id = row.originatorClientItemId;
  if (row.ctime !== null) message.ctime = row.ctime;
  if (row.mtime !== null) message.mtime = row.mtime;
  if (row.uniquePosition !== null) message.unique_position = row.uniquePosition;
  if (row.collaboration !== null) message.collaboration = row.collaboration;
  return message;
}
