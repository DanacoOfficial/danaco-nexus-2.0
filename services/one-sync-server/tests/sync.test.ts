// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/sync.test.ts
// Responsibility:   Implements sync.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomUUID } from 'node:crypto';
import { and, eq } from 'drizzle-orm';
import { startTestApp, type TestApp } from './app.js';
import {
  SyncTestClient,
  bookmarkSpecifics,
  encryptedEntity,
  encryptedPassword,
  entryWhere,
  firstResult,
  lengthField,
  nigoriSpecifics,
  plaintextPassword,
  preferenceSpecifics,
  sameBytes,
  updatesOf,
} from './sync-client.js';
import type { Database } from '../src/database/database.module.js';
import { syncEntities } from '../src/database/schema.js';
import {
  CommitResponseType,
  DataTypeId,
  ErrorType,
  PassphraseType,
  ProtocolError,
  defaultSpecifics,
  readFields,
  specificsInfo,
} from '../src/protocol/protocol.js';
import { GET_UPDATES_BATCH_SIZE } from '../src/sync/get-updates.js';

let testApp: TestApp;
let db: Database;
beforeAll(async () => {
  testApp = await startTestApp();
  db = testApp.db;
});
afterAll(async () => {
  await testApp.close();
});

const TYPES = [DataTypeId.NIGORI, DataTypeId.BOOKMARKS, DataTypeId.PASSWORDS];
const PREFERENCES = 37702;

async function account() {
  const userId = randomUUID();
  return { token: await testApp.nexus.token({ sub: userId }), userId };
}

/** Funkcja włącza u klienta frazę synchronizacji (Nigori CUSTOM_PASSPHRASE) — to warunek dla haseł. */
async function withCustomPassphrase(sync: SyncTestClient) {
  const initial = await sync.getUpdates(TYPES);
  const nigori = initial.get_updates?.entries.find(
    (entry) => entry.server_defined_unique_tag === 'google_chrome_nigori',
  );
  const committed = await sync.commit([
    { ...nigori, specifics: nigoriSpecifics(PassphraseType.CUSTOM), version: nigori?.version ?? 0 },
  ]);
  expect(committed.commit?.entryResponse[0]?.response_type).toBe(CommitResponseType.SUCCESS);
  return initial;
}

describe('protokół — format przewodowy', () => {
  it('rozpoznaje typ danych, szyfrowanie i frazę Nigori z nieprzezroczystych bajtów', () => {
    expect(specificsInfo(bookmarkSpecifics('Nexus'))).toEqual({
      dataTypeId: DataTypeId.BOOKMARKS,
      encrypted: false,
      passphraseType: undefined,
    });
    expect(specificsInfo(encryptedPassword('x')).encrypted).toBe(true);
    expect(specificsInfo(plaintextPassword('x')).encrypted).toBe(false);
    expect(specificsInfo(encryptedEntity(PREFERENCES, 'x'))).toMatchObject({
      dataTypeId: PREFERENCES,
      encrypted: true,
    });
    expect(specificsInfo(defaultSpecifics(DataTypeId.NIGORI)).passphraseType).toBe(
      PassphraseType.IMPLICIT,
    );
    expect(specificsInfo(nigoriSpecifics(PassphraseType.CUSTOM)).passphraseType).toBe(
      PassphraseType.CUSTOM,
    );
    // Pola stałej długości (fixed64, fixed32) są pomijane poprawnie.
    const fixed = Uint8Array.from([0x09, 1, 2, 3, 4, 5, 6, 7, 8, 0x15, 1, 2, 3, 4]);
    expect(readFields(fixed).map((field) => field.number)).toEqual([1, 2]);
  });

  it('odrzuca uszkodzone dane', () => {
    expect(() => readFields(Uint8Array.from([0x0a, 5, 1]))).toThrow(ProtocolError);
    expect(() => readFields(Uint8Array.from([0x80]))).toThrow('varint');
    expect(() => readFields(Uint8Array.from([0x00]))).toThrow('numerze 0');
    expect(() => readFields(Uint8Array.from([0x0b]))).toThrow('typ przewodowy');
    expect(() => readFields(Uint8Array.from([0x09, 1]))).toThrow(ProtocolError);
    expect(() => specificsInfo(Uint8Array.from([0x08, 1]))).toThrow('bez pola typu');
    expect(defaultSpecifics(DataTypeId.BOOKMARKS)).toEqual(Uint8Array.from([0xc2, 0x88, 0x10, 0]));
  });
});

describe('synchronizacja dwóch klientów', () => {
  it('zakładki i hasła trafiają do drugiego klienta; serwer przechowuje hasła wyłącznie zaszyfrowane', async () => {
    const { token, userId } = await account();
    const laptop = new SyncTestClient({ app: testApp.app, token });
    const phone = new SyncTestClient({ app: testApp.app, token, gzip: true });

    const initial = await withCustomPassphrase(laptop);
    // Bez GCM/FCM (ADR-0041) każda odpowiedź ustawia interwał odpytywania klienta.
    expect(initial.client_command?.set_sync_poll_interval).toBe(120);
    const entries = updatesOf(initial).entries;
    expect(entries.map((entry) => entry.server_defined_unique_tag).sort()).toEqual([
      'bookmark_bar',
      'google_chrome_bookmarks',
      'google_chrome_nigori',
      'other_bookmarks',
      'synced_bookmarks',
    ]);
    const bookmarkBar = entryWhere(
      entries,
      (entry) => entry.server_defined_unique_tag === 'bookmark_bar',
    );
    expect(bookmarkBar.parent_id_string).toBe(`${DataTypeId.BOOKMARKS}_google_chrome_bookmarks`);

    const folderId = randomUUID();
    const bookmarkId = randomUUID();
    const committed = await laptop.commit([
      {
        id_string: folderId,
        parent_id_string: bookmarkBar.id_string ?? '',
        version: 0,
        name: 'Projekty',
        folder: true,
        specifics: bookmarkSpecifics('Projekty'),
        unique_position: lengthField(1, 'pos-1'),
        ctime: 1_700_000_000_000,
        mtime: 1_700_000_000_000,
      },
      {
        id_string: bookmarkId,
        parent_id_string: folderId,
        version: 0,
        name: 'Nexus',
        specifics: bookmarkSpecifics('Nexus', 'https://nexus.test/'),
        unique_position: lengthField(1, 'pos-2'),
        client_tag_hash: 'bookmark-tag',
      },
      {
        id_string: 'temp-password',
        version: 0,
        client_tag_hash: 'password-tag-1',
        specifics: encryptedPassword('ciphertext-of-S3cret-Passw0rd'),
      },
    ]);
    expect(committed.commit?.entryResponse.map((result) => result.response_type)).toEqual([
      1, 1, 1,
    ]);
    expect(firstResult(committed).id_string).toBe(`${DataTypeId.BOOKMARKS}_${folderId}`);

    const received = await phone.getUpdates(TYPES);
    const phoneEntries = updatesOf(received).entries;
    const bookmark = entryWhere(
      phoneEntries,
      (entry) => entry.originator_client_item_id === bookmarkId,
    );
    expect(bookmark).toMatchObject({
      parent_id_string: `${DataTypeId.BOOKMARKS}_${folderId}`,
      originator_cache_guid: laptop.cacheGuid,
      client_tag_hash: 'bookmark-tag',
      name: 'Nexus',
    });
    expect(sameBytes(bookmark.specifics, bookmarkSpecifics('Nexus', 'https://nexus.test/'))).toBe(
      true,
    );
    const password = entryWhere(
      phoneEntries,
      (entry) => entry.client_tag_hash === 'password-tag-1',
    );
    expect(sameBytes(password.specifics, encryptedPassword('ciphertext-of-S3cret-Passw0rd'))).toBe(
      true,
    );
    const nigori = entryWhere(
      phoneEntries,
      (entry) => entry.server_defined_unique_tag === 'google_chrome_nigori',
    );
    expect(specificsInfo(nigori.specifics ?? new Uint8Array()).passphraseType).toBe(
      PassphraseType.CUSTOM,
    );
    // Fraza użytkownika: serwer nie wydaje klucza Keystore, jeśli klient o niego nie prosi.
    expect(updatesOf(received).encryption_keys).toEqual([]);

    const stored = await db
      .select()
      .from(syncEntities)
      .where(
        and(eq(syncEntities.userId, userId), eq(syncEntities.dataTypeId, DataTypeId.PASSWORDS)),
      );
    expect(stored).toHaveLength(1);
    const [storedPassword] = stored;
    if (storedPassword === undefined) throw new Error('brak hasła w bazie');
    expect(storedPassword.encrypted).toBe(true);
    expect(specificsInfo(storedPassword.specifics).encrypted).toBe(true);
    expect(storedPassword.specifics.includes(Buffer.from('S3cret-Passw0rd'))).toBe(true);
    // Treść leży wyłącznie w polu EncryptedData — nie ma pól haseł jawnym tekstem (username/password_value).
    const [encryptedData] = readFields(storedPassword.specifics);
    const inner = readFields(encryptedData?.value as Uint8Array);
    expect(inner.map((field) => field.number)).toEqual([1]);

    // Przyrostowe pobranie po zmianie na laptopie zwraca tylko nowszą wersję.
    const updated = await laptop.commit([
      {
        ...bookmark,
        specifics: bookmarkSpecifics('Nexus One', 'https://nexus.test/'),
        name: 'Nexus One',
      },
    ]);
    expect(firstResult(updated).response_type).toBe(CommitResponseType.SUCCESS);
    const incremental = updatesOf(await phone.getUpdates(TYPES));
    expect(incremental.entries.map((entry) => entry.name)).toEqual(['Nexus One']);
    expect(incremental.changes_remaining).toBe(0);
  });

  it('wykrywa konflikty wersji i obsługuje przywrócenie po usunięciu', async () => {
    const { token } = await account();
    const first = new SyncTestClient({ app: testApp.app, token });
    const second = new SyncTestClient({ app: testApp.app, token });
    await first.getUpdates([PREFERENCES]);
    await second.getUpdates([PREFERENCES]);

    const created = await first.commit([
      {
        id_string: 'p1',
        version: 0,
        client_tag_hash: 'pref-theme',
        specifics: preferenceSpecifics('theme', 'dark'),
      },
    ]);
    const createdResult = firstResult(created);
    const serverId = createdResult.id_string ?? '';
    const version = createdResult.version ?? 0;
    expect(serverId).toBe(`${PREFERENCES}_pref-theme`);

    const duplicate = await second.commit([
      {
        id_string: 'p2',
        version: 0,
        client_tag_hash: 'pref-theme',
        specifics: preferenceSpecifics('theme', 'light'),
      },
    ]);
    expect(firstResult(duplicate)).toMatchObject({
      response_type: CommitResponseType.CONFLICT,
      version,
    });

    const stale = await second.commit([
      {
        id_string: serverId,
        version: version - 1,
        client_tag_hash: 'pref-theme',
        specifics: preferenceSpecifics('theme', 'light'),
      },
    ]);
    expect(firstResult(stale).response_type).toBe(CommitResponseType.CONFLICT);

    const removed = await first.commit([
      {
        id_string: serverId,
        version,
        deleted: true,
        client_tag_hash: 'pref-theme',
        specifics: preferenceSpecifics('theme', 'dark'),
      },
    ]);
    expect(firstResult(removed).response_type).toBe(CommitResponseType.SUCCESS);
    const tombstones = await second.getUpdates([PREFERENCES]);
    expect(updatesOf(tombstones).entries[0]).toMatchObject({
      id_string: serverId,
      deleted: true,
      client_tag_hash: 'pref-theme',
    });

    const fresh = new SyncTestClient({ app: testApp.app, token });
    const initial = await fresh.getUpdates([PREFERENCES]);
    expect(updatesOf(initial).entries).toEqual([]);

    const recreated = await second.commit([
      {
        id_string: 'p3',
        version: 0,
        client_tag_hash: 'pref-theme',
        specifics: preferenceSpecifics('theme', 'system'),
      },
    ]);
    expect(firstResult(recreated).response_type).toBe(CommitResponseType.SUCCESS);
  });

  it('usunięcie folderu zakładek usuwa poddrzewo', async () => {
    const { token } = await account();
    const sync = new SyncTestClient({ app: testApp.app, token });
    const initial = await sync.getUpdates([DataTypeId.BOOKMARKS]);
    const other = entryWhere(
      updatesOf(initial).entries,
      (entry) => entry.server_defined_unique_tag === 'other_bookmarks',
    );
    const [folder, child, grandchild] = [randomUUID(), randomUUID(), randomUUID()];
    const created = await sync.commit([
      {
        id_string: folder,
        parent_id_string: other?.id_string ?? '',
        version: 0,
        folder: true,
        name: 'A',
        specifics: bookmarkSpecifics('A'),
      },
      {
        id_string: child,
        parent_id_string: folder,
        version: 0,
        folder: true,
        name: 'B',
        specifics: bookmarkSpecifics('B'),
      },
      {
        id_string: grandchild,
        parent_id_string: child,
        version: 0,
        name: 'C',
        specifics: bookmarkSpecifics('C', 'https://c.test/'),
      },
    ]);
    const folderResult = firstResult(created);
    await sync.getUpdates([DataTypeId.BOOKMARKS]);
    const deleted = await sync.commit([
      {
        id_string: folderResult.id_string ?? '',
        version: folderResult.version ?? 0,
        deleted: true,
        specifics: bookmarkSpecifics('A'),
      },
    ]);
    expect(firstResult(deleted).response_type).toBe(CommitResponseType.SUCCESS);
    const updates = await sync.getUpdates([DataTypeId.BOOKMARKS]);
    expect(updatesOf(updates).entries.filter((entry) => entry.deleted).length).toBe(3);

    const permanent = await sync.commit([
      {
        id_string: other.id_string ?? '',
        version: other.version ?? 0,
        specifics: bookmarkSpecifics('x'),
      },
    ]);
    expect(firstResult(permanent).response_type).toBe(CommitResponseType.INVALID_MESSAGE);
    const badUuid = await sync.commit([
      {
        id_string: 'NIE-UUID',
        parent_id_string: other.id_string ?? '',
        version: 0,
        specifics: bookmarkSpecifics('x'),
      },
    ]);
    expect(firstResult(badUuid).response_type).toBe(CommitResponseType.INVALID_MESSAGE);
  });
});

describe('szyfrowanie end-to-end danych wrażliwych', () => {
  it('odrzuca hasła bez frazy synchronizacji, niezaszyfrowane i powrót z frazy do Keystore', async () => {
    const { token } = await account();
    const sync = new SyncTestClient({ app: testApp.app, token });
    const initial = updatesOf(await sync.getUpdates(TYPES, { needKey: true }));
    expect(initial.encryption_keys).toHaveLength(1);
    expect(initial.encryption_keys[0]).toHaveLength(16);
    const nigori = entryWhere(
      initial.entries,
      (entry) => entry.server_defined_unique_tag === 'google_chrome_nigori',
    );

    const withoutPassphrase = await sync.commit([
      { id_string: 'x', version: 0, client_tag_hash: 'pw', specifics: encryptedPassword('c') },
    ]);
    expect(firstResult(withoutPassphrase)).toMatchObject({
      response_type: CommitResponseType.INVALID_MESSAGE,
      error_message: expect.stringContaining('Custom Passphrase'),
    });

    // Tryb Keystore: serwer odsyła klucz razem z Nigori (klient potrzebuje go do odszyfrowania).
    const keystore = await sync.commit([
      { ...nigori, specifics: nigoriSpecifics(PassphraseType.KEYSTORE) },
    ]);
    const keystoreVersion = firstResult(keystore).version ?? 0;
    const other = new SyncTestClient({ app: testApp.app, token });
    expect(updatesOf(await other.getUpdates([DataTypeId.NIGORI])).encryption_keys).toHaveLength(1);

    const custom = await sync.commit([
      { ...nigori, version: keystoreVersion, specifics: nigoriSpecifics(PassphraseType.CUSTOM) },
    ]);
    const customVersion = firstResult(custom).version ?? 0;
    const plain = await sync.commit([
      { id_string: 'x', version: 0, client_tag_hash: 'pw', specifics: plaintextPassword('S3cret') },
    ]);
    expect(firstResult(plain).error_message).toContain('zaszyfrowane');
    const autofill = await sync.commit([
      {
        id_string: 'a',
        version: 0,
        client_tag_hash: 'addr',
        specifics: encryptedEntity(DataTypeId.AUTOFILL_PROFILE, 'c'),
      },
    ]);
    expect(firstResult(autofill).response_type).toBe(CommitResponseType.SUCCESS);

    const downgrade = await sync.commit([
      { ...nigori, version: customVersion, specifics: nigoriSpecifics(PassphraseType.KEYSTORE) },
    ]);
    expect(firstResult(downgrade).error_message).toContain('resetu');
    const deletedNigori = await sync.commit([{ ...nigori, version: customVersion, deleted: true }]);
    expect(firstResult(deletedNigori).error_message).toContain('stałą');
  });
});

describe('pola opcjonalne protokołu', () => {
  it('commit bez cache_guid i wersji, aktualizacja bez tagu, nagrobek z metadanymi współpracy', async () => {
    const { token, userId } = await account();
    const sync = new SyncTestClient({ app: testApp.app, token });
    await sync.getUpdates([PREFERENCES, DataTypeId.BOOKMARKS]);
    const created = await sync.send({
      message_contents: 1,
      commit: {
        entries: [{ client_tag_hash: 'bez-wersji', specifics: preferenceSpecifics('a', '1') }],
      },
    });
    const entry = firstResult(created);
    expect(entry).toMatchObject({
      response_type: CommitResponseType.SUCCESS,
      id_string: `${PREFERENCES}_bez-wersji`,
    });
    const entryId = entry.id_string ?? '';

    const updated = await sync.commit([
      {
        id_string: entryId,
        version: entry.version ?? 0,
        specifics: preferenceSpecifics('a', '2'),
      },
    ]);
    const [row] = await db
      .select()
      .from(syncEntities)
      .where(and(eq(syncEntities.userId, userId), eq(syncEntities.id, entryId)));
    expect(row).toMatchObject({ clientTagHash: 'bez-wersji' });

    const tombstone = await sync.commit([
      {
        id_string: entryId,
        version: firstResult(updated).version ?? 0,
        deleted: true,
        collaboration: lengthField(1, 'collab-1'),
        specifics: preferenceSpecifics('a', '2'),
      },
    ]);
    expect(firstResult(tombstone).response_type).toBe(CommitResponseType.SUCCESS);
    const [tombstoneEntry] = updatesOf(await sync.getUpdates([PREFERENCES])).entries;
    expect(Buffer.from(tombstoneEntry?.collaboration ?? []).toString()).toContain('collab-1');

    const orphan = await sync.commit([
      {
        id_string: randomUUID(),
        version: 0,
        name: 'Bez rodzica',
        specifics: bookmarkSpecifics('x'),
      },
    ]);
    expect(firstResult(orphan).response_type).toBe(CommitResponseType.SUCCESS);

    const emptyCommit = await sync.send({ message_contents: 1 });
    expect(emptyCommit.commit?.entryResponse ?? []).toEqual([]);
    await sync.send({ message_contents: 2 }, 400);
    const unknownType = await sync.send({
      message_contents: 2,
      get_updates: { from_progress_marker: [{}] },
    });
    expect(updatesOf(unknownType).entries).toEqual([]);
  });
});

describe('cykl życia magazynu i obsługa błędów', () => {
  it('reset danych zmienia „urodziny”, a stare żądania dostają NOT_MY_BIRTHDAY', async () => {
    const { token } = await account();
    const sync = new SyncTestClient({ app: testApp.app, token });
    const other = new SyncTestClient({ app: testApp.app, token });
    await sync.getUpdates([PREFERENCES]);
    await other.getUpdates([PREFERENCES]);
    await sync.commit([
      {
        id_string: 'p',
        version: 0,
        client_tag_hash: 't',
        specifics: preferenceSpecifics('a', 'b'),
      },
    ]);
    const before = sync.birthday;
    const cleared = await sync.send({ message_contents: 5, clear_server_data: new Uint8Array() });
    expect(cleared.error_code).toBe(ErrorType.SUCCESS);
    expect(cleared.store_birthday).not.toBe(before);

    const stale = await other.getUpdates([PREFERENCES]);
    expect(stale.error_code).toBe(ErrorType.NOT_MY_BIRTHDAY);
    const restarted = new SyncTestClient({ app: testApp.app, token });
    expect((await restarted.getUpdates([PREFERENCES])).get_updates?.entries).toEqual([]);
  });

  it('dzieli duże odpowiedzi na partie z changes_remaining', async () => {
    const { token } = await account();
    const sync = new SyncTestClient({ app: testApp.app, token });
    await sync.getUpdates([PREFERENCES]);
    const entries = Array.from({ length: GET_UPDATES_BATCH_SIZE + 5 }, (_, index) => ({
      id_string: `p${index}`,
      version: 0,
      client_tag_hash: `tag-${index}`,
      specifics: preferenceSpecifics(`key-${index}`, 'v'),
    }));
    await sync.commit(entries);
    const reader = new SyncTestClient({ app: testApp.app, token });
    const firstBatch = await reader.getUpdates([PREFERENCES]);
    expect(firstBatch.get_updates?.entries).toHaveLength(GET_UPDATES_BATCH_SIZE);
    expect(firstBatch.get_updates?.changes_remaining).toBe(5);
    const secondBatch = await reader.getUpdates([PREFERENCES]);
    expect(secondBatch.get_updates?.entries).toHaveLength(5);
    expect(secondBatch.get_updates?.changes_remaining).toBe(0);
  });

  it('odrzuca żądania bez tokenu, uszkodzone i sprzeczne z kontraktem protokołu', async () => {
    const { token } = await account();
    const unauthorized = await testApp.app.inject({
      method: 'POST',
      url: '/v1/sync/command/',
      headers: { 'content-type': 'application/octet-stream' },
      payload: Buffer.from([]),
    });
    expect(unauthorized.statusCode).toBe(401);
    const post = (payload: Buffer, type = 'application/octet-stream') =>
      testApp.app.inject({
        method: 'POST',
        url: '/v1/sync/command',
        headers: { authorization: `Bearer ${token}`, 'content-type': type },
        payload,
      });
    expect((await post(Buffer.from([0xff, 0xff]))).json()).toMatchObject({
      status: 400,
      code: 'invalid_sync_message',
    });
    expect((await post(Buffer.from('{}'), 'application/json')).json()).toMatchObject({
      code: 'invalid_sync_message',
    });

    const sync = new SyncTestClient({ app: testApp.app, token });
    await sync.send({ message_contents: 3 }, 400);
    await sync.send({ message_contents: 2, get_updates: { from_progress_marker: [] } }, 400);
    await sync.send(
      {
        message_contents: 2,
        get_updates: {
          from_progress_marker: [
            { data_type_id: PREFERENCES, token: new TextEncoder().encode('7') },
          ],
        },
      },
      400,
    );
    const garbageToken = await sync.send({
      message_contents: 2,
      get_updates: {
        from_progress_marker: [
          { data_type_id: PREFERENCES, token: new TextEncoder().encode('abc') },
        ],
      },
    });
    expect(garbageToken.error_code).toBe(ErrorType.SUCCESS);

    const invalid = await sync.commit([
      { id_string: 'bez-specifics', version: 0 },
      {
        id_string: 'usuniecie',
        version: 0,
        deleted: true,
        specifics: preferenceSpecifics('a', 'b'),
      },
      { id_string: 'bez-tagu', version: 0, specifics: preferenceSpecifics('a', 'b') },
    ]);
    expect(invalid.commit?.entryResponse.map((entry) => entry.response_type)).toEqual([4, 4, 4]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
