// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/sync-client.ts
// Responsibility:   Implements sync-client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { randomUUID } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { expect } from 'vitest';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import {
  DataTypeId,
  decodeResponse,
  encodeClientMessage,
  type ClientToServerMessage,
  type ClientToServerResponse,
  type CommitEntryResponse,
  type SyncEntityMessage,
} from '../src/protocol/protocol.js';

/** Poniższe funkcje kodują protobuf pól specifics w testach (odpowiednik `EntitySpecifics` klienta Chromium). */
function varint(value: number): number[] {
  const bytes: number[] = [];
  let remaining = value;
  do {
    let byte = remaining & 0x7f;
    remaining = Math.floor(remaining / 128);
    if (remaining > 0) byte |= 0x80;
    bytes.push(byte);
  } while (remaining > 0);
  return bytes;
}

export function lengthField(number: number, content: Uint8Array | string): Uint8Array {
  const bytes = typeof content === 'string' ? new TextEncoder().encode(content) : content;
  return Uint8Array.from([...varint((number << 3) | 2), ...varint(bytes.length), ...bytes]);
}

export function varintField(number: number, value: number): Uint8Array {
  return Uint8Array.from([...varint(number << 3), ...varint(value)]);
}

const concat = (...parts: Uint8Array[]) => Uint8Array.from(parts.flatMap((part) => [...part]));

/** Funkcja buduje BookmarkSpecifics: url = 1, legacy_canonicalized_title = 6 (wystarczające do porównania bajtów). */
export const bookmarkSpecifics = (title: string, url = '') =>
  lengthField(DataTypeId.BOOKMARKS, concat(lengthField(1, url), lengthField(6, title)));

/** PasswordSpecifics.encrypted (EncryptedData: key_name = 1, blob = 2). */
export const encryptedPassword = (ciphertext: string) =>
  lengthField(
    DataTypeId.PASSWORDS,
    lengthField(1, concat(lengthField(1, 'custom-key'), lengthField(2, ciphertext))),
  );

/** PasswordSpecifics bez szyfrowania — to, czego serwer nie może przyjąć (client_only_encrypted_data = 2). */
export const plaintextPassword = (password: string) =>
  lengthField(DataTypeId.PASSWORDS, lengthField(2, lengthField(4, password)));

export const nigoriSpecifics = (passphraseType: number) =>
  lengthField(DataTypeId.NIGORI, concat(lengthField(2, 'keybag'), varintField(30, passphraseType)));

export const preferenceSpecifics = (name: string, value: string) =>
  lengthField(37702, concat(lengthField(1, name), lengthField(2, value)));

/** Funkcja buduje EntitySpecifics z polem `encrypted` i pustym polem typu (tryb „szyfruj wszystko” klienta). */
export const encryptedEntity = (dataTypeId: number, ciphertext: string) =>
  concat(
    lengthField(1, concat(lengthField(1, 'custom-key'), lengthField(2, ciphertext))),
    lengthField(dataTypeId, new Uint8Array()),
  );

export interface SyncClientOptions {
  app: NestFastifyApplication;
  token: string;
  gzip?: boolean;
}

/**
 * Klient protokołu Chromium Sync do testów: przechowuje `store_birthday` i znaczniki postępu per typ,
 * jak `SyncManagerImpl`, i wysyła żądania przez warstwę HTTP usługi.
 */
export class SyncTestClient {
  readonly cacheGuid = randomUUID();
  birthday: string | undefined;
  readonly markers = new Map<number, Uint8Array>();

  constructor(private readonly options: SyncClientOptions) {}

  async send(
    message: ClientToServerMessage,
    expectedStatus = 200,
  ): Promise<ClientToServerResponse> {
    const encoded = encodeClientMessage({
      share: 'anna@nexus.test',
      protocol_version: 99,
      ...(this.birthday === undefined ? {} : { store_birthday: this.birthday }),
      ...message,
    });
    const response = await this.options.app.inject({
      method: 'POST',
      url: '/v1/sync/command/?client=Chromium&client_id=test',
      headers: {
        authorization: `Bearer ${this.options.token}`,
        'content-type': 'application/octet-stream',
        ...(this.options.gzip === true ? { 'content-encoding': 'gzip' } : {}),
      },
      payload: Buffer.from(this.options.gzip === true ? gzipSync(encoded) : encoded),
    });
    expect(response.statusCode, response.body).toBe(expectedStatus);
    if (expectedStatus !== 200) return { error_code: -1 };
    const decoded = decodeResponse(response.rawPayload);
    if (decoded.store_birthday !== undefined && decoded.store_birthday !== '')
      this.birthday = decoded.store_birthday;
    return decoded;
  }

  async getUpdates(types: number[], options: { needKey?: boolean } = {}) {
    const response = await this.send({
      message_contents: 2,
      get_updates: {
        from_progress_marker: types.map((type) => ({
          data_type_id: type,
          ...(this.markers.has(type) ? { token: this.markers.get(type) } : {}),
        })),
        need_encryption_key: options.needKey === true,
        get_updates_origin: 3,
      },
    });
    for (const marker of response.get_updates?.new_progress_marker ?? []) {
      this.markers.set(marker.data_type_id ?? 0, marker.token ?? new Uint8Array());
    }
    return response;
  }

  commit(entries: SyncEntityMessage[]) {
    return this.send({ message_contents: 1, commit: { entries, cache_guid: this.cacheGuid } });
  }
}

/** Sekcja GetUpdates odpowiedzi; jej brak przerywa test. */
export function updatesOf(response: ClientToServerResponse) {
  if (response.get_updates === undefined) throw new Error('odpowiedź bez get_updates');
  return response.get_updates;
}

/** Pierwszy wynik commitu; brak przerywa test. */
export function firstResult(response: ClientToServerResponse): CommitEntryResponse {
  const result = response.commit?.entryResponse[0];
  if (result === undefined) throw new Error('odpowiedź commit bez wyniku');
  return result;
}

/** Wpis spełniający warunek; brak przerywa test. */
export function entryWhere(
  entries: SyncEntityMessage[],
  predicate: (entry: SyncEntityMessage) => boolean,
): SyncEntityMessage {
  const entry = entries.find(predicate);
  if (entry === undefined) throw new Error('brak oczekiwanego wpisu');
  return entry;
}

export function sameBytes(actual: Uint8Array | undefined, expected: Uint8Array): boolean {
  return actual !== undefined && Buffer.from(actual).equals(Buffer.from(expected));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
