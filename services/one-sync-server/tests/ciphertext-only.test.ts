// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/ciphertext-only.test.ts
// Responsibility:   Implements ciphertext-only.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomUUID } from 'node:crypto';
import { and, eq, inArray, sql } from 'drizzle-orm';
import { syncEntities } from '../src/database/schema.js';
import { CommitResponseType, DataTypeId, PassphraseType } from '../src/protocol/protocol.js';
import { SENSITIVE_TYPES } from '../src/sync/commit.js';
import { startTestApp, type TestApp } from './app.js';
import {
  SyncTestClient,
  encryptedEntity,
  encryptedPassword,
  lengthField,
  nigoriSpecifics,
  plaintextPassword,
} from './sync-client.js';

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

const PLAINTEXT_MARKER = 'JawnyTekstHasla-7f3a';
const sensitive = [...SENSITIVE_TYPES];

/** Funkcja tworzy klienta z włączoną frazą synchronizacji (Nigori CUSTOM_PASSPHRASE) — to warunek przyjęcia danych
wrażliwych. */
async function clientWithCustomPassphrase(userId: string): Promise<SyncTestClient> {
  const client = new SyncTestClient({
    app: testApp.app,
    token: await testApp.nexus.token({ sub: userId }),
  });
  const initial = await client.getUpdates([DataTypeId.NIGORI]);
  const nigori = initial.get_updates?.entries.find(
    (entry) => entry.server_defined_unique_tag === 'google_chrome_nigori',
  );
  await client.commit([
    { ...nigori, version: nigori?.version ?? 0, specifics: nigoriSpecifics(PassphraseType.CUSTOM) },
  ]);
  return client;
}

describe('wymaganie kontraktu Sync: w bazie tylko szyfrogramy danych wrażliwych, zapis niezaszyfrowany przez API kończy się kodem 422', () => {
  it('odrzuca zapis jawny każdego typu wrażliwego i nie zostawia jego treści w bazie', async () => {
    const userId = randomUUID();
    const client = await clientWithCustomPassphrase(userId);
    const plaintextEntries = [
      {
        id_string: 'p',
        version: 0,
        client_tag_hash: 'jawne-haslo',
        specifics: plaintextPassword(PLAINTEXT_MARKER),
      },
      ...sensitive
        .filter((type) => type !== DataTypeId.PASSWORDS)
        .map((type) => ({
          id_string: `t${type}`,
          version: 0,
          client_tag_hash: `jawne-${type}`,
          // Pole typu ma treść jawną i nie ma pola `encrypted`.
          specifics: lengthField(type, PLAINTEXT_MARKER),
        })),
    ];
    const response = await client.commit(plaintextEntries);
    const results = response.commit?.entryResponse ?? [];
    expect(results).toHaveLength(plaintextEntries.length);
    for (const result of results) {
      expect(result.response_type).toBe(CommitResponseType.INVALID_MESSAGE);
    }

    const rows = await testApp.db
      .select({ id: syncEntities.id })
      .from(syncEntities)
      .where(and(eq(syncEntities.userId, userId), inArray(syncEntities.dataTypeId, sensitive)));
    expect(rows).toEqual([]);
    const marker = Buffer.from(PLAINTEXT_MARKER);
    const found = await testApp.db
      .select({ id: syncEntities.id })
      .from(syncEntities)
      .where(
        and(
          eq(syncEntities.userId, userId),
          sql`position(${marker} in ${syncEntities.specifics}) > 0`,
        ),
      );
    expect(found).toEqual([]);
  });

  it('każdy zapisany wiersz typu wrażliwego jest zaszyfrowany kluczem użytkownika', async () => {
    const userId = randomUUID();
    const client = await clientWithCustomPassphrase(userId);
    const encrypted = [
      {
        id_string: 'p',
        version: 0,
        client_tag_hash: 'haslo',
        specifics: encryptedPassword('szyfrogram-1'),
      },
      ...sensitive
        .filter((type) => type !== DataTypeId.PASSWORDS)
        .map((type) => ({
          id_string: `t${type}`,
          version: 0,
          client_tag_hash: `tag-${type}`,
          specifics: encryptedEntity(type, 'szyfrogram'),
        })),
    ];
    const response = await client.commit(encrypted);
    for (const result of response.commit?.entryResponse ?? []) {
      expect(result.response_type).toBe(CommitResponseType.SUCCESS);
    }

    const rows = await testApp.db
      .select({ type: syncEntities.dataTypeId, encrypted: syncEntities.encrypted })
      .from(syncEntities)
      .where(and(eq(syncEntities.userId, userId), inArray(syncEntities.dataTypeId, sensitive)));
    expect(rows).toHaveLength(sensitive.length);
    expect(rows.every((row) => row.encrypted)).toBe(true);
    const unencrypted = await testApp.db
      .select({ id: syncEntities.id })
      .from(syncEntities)
      .where(
        and(
          inArray(syncEntities.dataTypeId, sensitive),
          eq(syncEntities.encrypted, false),
          eq(syncEntities.deleted, false),
        ),
      );
    expect(unencrypted).toEqual([]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
