// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/sync.service.ts
// Responsibility:   Implements sync.service.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Inject, Injectable } from '@nestjs/common';
import { and, eq } from 'drizzle-orm';
import { randomBytes } from 'node:crypto';
import { FIELD_CIPHER, FieldCipher, randomToken } from '../common/crypto.js';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { syncAccounts, syncEntities } from '../database/schema.js';
import {
  ErrorType,
  MessageContents,
  type ClientToServerMessage,
  type ClientToServerResponse,
} from '../protocol/protocol.js';
import { commit } from './commit.js';
import { NIGORI_ID } from './entity-ids.js';
import { getUpdates } from './get-updates.js';
import { InvalidSyncRequest } from './sync-errors.js';
import type { AccountRow, Transaction, VersionState } from './sync-types.js';
import { createTopLevel } from './top-level-entities.js';

const KEYSTORE_KEY_BYTES = 16;
const BIRTHDAY_BYTES = 12;

const keystoreContext = (userId: string) => `sync-keystore:${userId}`;

/**
 * Klasa jest serwerem protokołu Chromium Sync (ADR-0005) o semantyce `LoopbackServer` z Chromium 154
 * (`components/sync/engine/loopback_server/`), z wykrywaniem konfliktów wersji (tryb serwera produkcyjnego). Wszystkie operacje konta są serializowane blokadą wiersza `sync_accounts`.
 */
@Injectable()
export class SyncService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(FIELD_CIPHER) private readonly cipher: FieldCipher,
    @Inject(APP_CONFIG) private readonly config: Pick<AppConfig, 'SYNC_POLL_INTERVAL_SECONDS'>,
  ) {}

  /** Usuwa dane Sync konta (usunięcie konta w Nexus Home, ADR-0042); konto bez danych — bez zmian. */
  async deleteAccount(userId: string): Promise<void> {
    await this.db.transaction(async (tx) => {
      await tx.delete(syncEntities).where(eq(syncEntities.userId, userId));
      await tx.delete(syncAccounts).where(eq(syncAccounts.userId, userId));
    });
  }

  async handle(userId: string, message: ClientToServerMessage): Promise<ClientToServerResponse> {
    return this.db.transaction(async (tx) => {
      const account = await this.lockAccount(tx, userId);
      const birthday = message.store_birthday;
      if (birthday !== undefined && birthday !== '' && birthday !== account.storeBirthday) {
        return { error_code: ErrorType.NOT_MY_BIRTHDAY, store_birthday: account.storeBirthday };
      }
      const state = { version: account.version };
      const response: ClientToServerResponse = { error_code: ErrorType.SUCCESS };
      await this.dispatch(tx, userId, message, account, state, response);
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

  private async dispatch(
    tx: Transaction,
    userId: string,
    message: ClientToServerMessage,
    account: AccountRow,
    state: VersionState,
    response: ClientToServerResponse,
  ): Promise<void> {
    switch (message.message_contents) {
      case MessageContents.GET_UPDATES:
        response.get_updates = await getUpdates(tx, userId, message, state, () =>
          this.keystoreKey(userId, account.keystoreKeyEncrypted),
        );
        return;
      case MessageContents.COMMIT:
        response.commit = { entryResponse: await commit(tx, userId, message, state) };
        return;
      case MessageContents.CLEAR_SERVER_DATA:
        account.storeBirthday = await this.clear(tx, userId, state);
        response.clear_server_data = {};
        return;
      default:
        throw new InvalidSyncRequest(
          `Nieobsługiwany rodzaj wiadomości ${message.message_contents}`,
        );
    }
  }

  /** Blokada konta na czas żądania; pierwsze żądanie zakłada konto i encje stałe. */
  private async lockAccount(tx: Transaction, userId: string): Promise<AccountRow> {
    await tx
      .insert(syncAccounts)
      .values({
        userId,
        storeBirthday: randomToken(BIRTHDAY_BYTES),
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
      await createTopLevel(tx, userId, state);
      account.version = state.version;
      await tx
        .update(syncAccounts)
        .set({ version: state.version })
        .where(eq(syncAccounts.userId, userId));
    }
    return account;
  }

  private newKeystoreKey(userId: string): Buffer {
    return this.cipher.encrypt(randomBytes(KEYSTORE_KEY_BYTES), keystoreContext(userId));
  }

  private keystoreKey(userId: string, envelope: Buffer): Buffer {
    return this.cipher.decrypt(envelope, keystoreContext(userId));
  }

  /** Metoda resetuje dane synchronizacji: nadaje nowe „urodziny” i nowy klucz Keystore oraz tworzy encje stałe od
  nowa. */
  private async clear(tx: Transaction, userId: string, state: VersionState): Promise<string> {
    await tx.delete(syncEntities).where(eq(syncEntities.userId, userId));
    const storeBirthday = randomToken(BIRTHDAY_BYTES);
    await tx
      .update(syncAccounts)
      .set({ storeBirthday, keystoreKeyEncrypted: this.newKeystoreKey(userId) })
      .where(eq(syncAccounts.userId, userId));
    await createTopLevel(tx, userId, state);
    return storeBirthday;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
