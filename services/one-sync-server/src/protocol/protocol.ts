// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/protocol/protocol.ts
// Responsibility:   Implements protocol.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import protobuf from 'protobufjs';

/**
 * Stała zawiera podzbiór protokołu Chromium Sync (`components/sync/protocol/*.proto`, Chromium 154) z identycznymi
 * numerami pól. Pola, których serwer nie interpretuje (`specifics`, `unique_position`, metadane
 * współpracy), są zadeklarowane jako `bytes` — format przewodowy wiadomości zagnieżdżonej jest taki sam,
 * więc serwer przechowuje i odsyła je bajt w bajt, także pola nowsze niż przypięta wersja klienta.
 */
const PROTOCOL = `
syntax = "proto2";
package nexus_sync;

message ChipBag { optional bytes server_chips = 1; }

message SyncEntity {
  optional string id_string = 1;
  optional string parent_id_string = 2;
  optional int64 version = 4;
  optional int64 mtime = 5;
  optional int64 ctime = 6;
  optional string name = 7;
  optional string non_unique_name = 8;
  optional string server_defined_unique_tag = 10;
  optional int64 position_in_parent = 15;
  optional string insert_after_item_id = 16;
  optional bool deleted = 18;
  optional string originator_cache_guid = 19;
  optional string originator_client_item_id = 20;
  optional bytes specifics = 21;
  optional bool folder = 22;
  optional string client_tag_hash = 23;
  optional bytes unique_position = 25;
  optional bytes collaboration = 27;
  optional bytes deletion_origin = 28;
  optional bytes attachment = 29;
}

message GarbageCollectionDirective { optional int64 version_watermark = 2; }

message DataTypeProgressMarker {
  optional int32 data_type_id = 1;
  optional bytes token = 2;
  optional bytes get_update_triggers = 5;
  optional GarbageCollectionDirective gc_directive = 6;
}

message CommitMessage {
  repeated SyncEntity entries = 1;
  optional string cache_guid = 2;
}

message GetUpdatesMessage {
  optional bool fetch_folders = 3;
  repeated DataTypeProgressMarker from_progress_marker = 6;
  optional bool streaming = 7;
  optional bool need_encryption_key = 8;
  optional int32 get_updates_origin = 9;
  optional bool is_retry = 10;
}

message ClientToServerMessage {
  optional string share = 1;
  optional int32 protocol_version = 2;
  optional int32 message_contents = 3;
  optional CommitMessage commit = 4;
  optional GetUpdatesMessage get_updates = 5;
  optional string store_birthday = 7;
  optional ChipBag bag_of_chips = 11;
  optional bytes clear_server_data = 15;
}

message CommitResponse {
  repeated group EntryResponse = 1 {
    optional int32 response_type = 2;
    optional string id_string = 3;
    optional int64 version = 6;
    optional string error_message = 9;
    optional int64 mtime = 10;
  }
}

message GetUpdatesResponse {
  repeated SyncEntity entries = 1;
  optional int64 changes_remaining = 4;
  repeated DataTypeProgressMarker new_progress_marker = 5;
  repeated bytes encryption_keys = 6;
}

message ClientCommand {
  optional int32 set_sync_poll_interval = 1;
  optional int32 max_commit_batch_size = 3;
  optional int32 throttle_delay_seconds = 5;
}

message ClientToServerError {
  optional int32 error_type = 1;
  optional string error_description = 2;
  optional int32 action = 4;
  repeated int32 error_data_type_ids = 5;
}

message ClearServerDataResponse {}

message ClientToServerResponse {
  optional CommitResponse commit = 1;
  optional GetUpdatesResponse get_updates = 2;
  optional int32 error_code = 4;
  optional string error_message = 5;
  optional string store_birthday = 6;
  optional ClientCommand client_command = 7;
  repeated int32 migrated_data_type_id = 12;
  optional ClientToServerError error = 13;
  optional ChipBag new_bag_of_chips = 14;
  optional ClearServerDataResponse clear_server_data = 15;
}
`;

const root = protobuf.parse(PROTOCOL, { keepCase: true }).root;
const ClientToServerMessageType = root.lookupType('nexus_sync.ClientToServerMessage');
const ClientToServerResponseType = root.lookupType('nexus_sync.ClientToServerResponse');

export const MessageContents = { COMMIT: 1, GET_UPDATES: 2, CLEAR_SERVER_DATA: 5 } as const;
export const ErrorType = {
  SUCCESS: 0,
  NOT_MY_BIRTHDAY: 2,
  THROTTLED: 3,
  TRANSIENT_ERROR: 8,
  DISABLED_BY_ADMIN: 10,
} as const;
export const CommitResponseType = {
  SUCCESS: 1,
  CONFLICT: 2,
  INVALID_MESSAGE: 4,
  OVER_QUOTA: 5,
  TRANSIENT_ERROR: 6,
} as const;

export interface SyncEntityMessage {
  id_string?: string;
  parent_id_string?: string;
  version?: number;
  mtime?: number;
  ctime?: number;
  name?: string;
  non_unique_name?: string;
  server_defined_unique_tag?: string;
  position_in_parent?: number;
  insert_after_item_id?: string;
  deleted?: boolean;
  originator_cache_guid?: string;
  originator_client_item_id?: string;
  specifics?: Uint8Array;
  folder?: boolean;
  client_tag_hash?: string;
  unique_position?: Uint8Array;
  collaboration?: Uint8Array;
  deletion_origin?: Uint8Array;
  attachment?: Uint8Array;
}

export interface ProgressMarker {
  data_type_id?: number;
  token?: Uint8Array;
  gc_directive?: { version_watermark?: number };
}

export interface ClientToServerMessage {
  share?: string;
  protocol_version?: number;
  message_contents?: number;
  commit?: { entries?: SyncEntityMessage[]; cache_guid?: string };
  get_updates?: {
    from_progress_marker?: ProgressMarker[];
    need_encryption_key?: boolean;
    get_updates_origin?: number;
  };
  store_birthday?: string;
  bag_of_chips?: { server_chips?: Uint8Array };
  clear_server_data?: Uint8Array;
}

export interface CommitEntryResponse {
  response_type: number;
  id_string?: string;
  version?: number;
  error_message?: string;
}

export interface ClientToServerResponse {
  /** Grupa proto2 `EntryResponse` — protobufjs nazywa pole `entryResponse`. */
  commit?: { entryResponse: CommitEntryResponse[] };
  get_updates?: {
    entries: SyncEntityMessage[];
    changes_remaining: number;
    new_progress_marker: ProgressMarker[];
    encryption_keys: Uint8Array[];
  };
  error_code: number;
  error_message?: string;
  store_birthday?: string;
  client_command?: { set_sync_poll_interval?: number; max_commit_batch_size?: number };
  error?: { error_type: number; error_description?: string };
  new_bag_of_chips?: { server_chips?: Uint8Array };
  clear_server_data?: Record<string, never>;
}

const CONVERSION = { longs: Number, bytes: Uint8Array, defaults: false, arrays: true } as const;

export function decodeClientMessage(bytes: Uint8Array): ClientToServerMessage {
  return ClientToServerMessageType.toObject(
    ClientToServerMessageType.decode(bytes),
    CONVERSION,
  ) as ClientToServerMessage;
}

export function encodeClientMessage(message: ClientToServerMessage): Uint8Array {
  return ClientToServerMessageType.encode(ClientToServerMessageType.fromObject(message)).finish();
}

export function encodeResponse(response: ClientToServerResponse): Uint8Array {
  return ClientToServerResponseType.encode(
    ClientToServerResponseType.fromObject(response),
  ).finish();
}

export function decodeResponse(bytes: Uint8Array): ClientToServerResponse {
  return ClientToServerResponseType.toObject(ClientToServerResponseType.decode(bytes), {
    ...CONVERSION,
    defaults: true,
  }) as ClientToServerResponse;
}

// Poniższe definicje odczytują pola najwyższego poziomu z nieprzezroczystych bajtów (format przewodowy protobuf).

interface WireField {
  readonly number: number;
  readonly wireType: number;
  /** Pole zawiera wartość varint albo treść pola o długości (wire type 2). */
  readonly value: bigint | Uint8Array;
}

function readVarint(bytes: Uint8Array, offset: number): [bigint, number] {
  let result = 0n;
  let shift = 0n;
  let position = offset;
  for (;;) {
    if (position >= bytes.length || shift > 63n) throw new ProtocolError('Nieprawidłowy varint');
    const byte = bytes[position] ?? 0;
    position += 1;
    result |= BigInt(byte & 0x7f) << shift;
    if ((byte & 0x80) === 0) return [result, position];
    shift += 7n;
  }
}

export class ProtocolError extends Error {}

/** Funkcja zwraca pola najwyższego poziomu wiadomości (bez rozpakowywania zagnieżdżeń). */
export function readFields(bytes: Uint8Array): WireField[] {
  const fields: WireField[] = [];
  let offset = 0;
  while (offset < bytes.length) {
    const [key, afterKey] = readVarint(bytes, offset);
    const number = Number(key >> 3n);
    const wireType = Number(key & 7n);
    if (number === 0) throw new ProtocolError('Pole o numerze 0');
    if (wireType === 0) {
      const [value, next] = readVarint(bytes, afterKey);
      fields.push({ number, wireType, value });
      offset = next;
    } else if (wireType === 2) {
      const [length, start] = readVarint(bytes, afterKey);
      const end = start + Number(length);
      if (end > bytes.length) throw new ProtocolError('Pole wykracza poza wiadomość');
      fields.push({ number, wireType, value: bytes.subarray(start, end) });
      offset = end;
    } else if (wireType === 1 || wireType === 5) {
      const size = wireType === 1 ? 8 : 4;
      if (afterKey + size > bytes.length) throw new ProtocolError('Pole wykracza poza wiadomość');
      fields.push({ number, wireType, value: bytes.subarray(afterKey, afterKey + size) });
      offset = afterKey + size;
    } else {
      throw new ProtocolError(`Nieobsługiwany typ przewodowy ${wireType}`);
    }
  }
  return fields;
}

/** Pole `encrypted` (EncryptedData) w EntitySpecifics i w PasswordSpecifics ma numer 1. */
const ENCRYPTED_FIELD = 1;
export const DataTypeId = {
  BOOKMARKS: 32904,
  PASSWORDS: 45873,
  NIGORI: 47745,
  AUTOFILL: 31729,
  AUTOFILL_PROFILE: 63951,
  WIFI_CONFIGURATION: 662827,
  WEBAUTHN_CREDENTIAL: 895275,
  CONTACT_INFO: 1034378,
} as const;
const NIGORI_PASSPHRASE_TYPE_FIELD = 30;
export const PassphraseType = {
  IMPLICIT: 1,
  KEYSTORE: 2,
  FROZEN_IMPLICIT: 3,
  CUSTOM: 4,
  TRUSTED_VAULT: 5,
} as const;

export interface SpecificsInfo {
  /** Pole zawiera numer pola typu w EntitySpecifics — identyfikator typu danych w protokole. */
  readonly dataTypeId: number;
  /** Pole oznacza treść zaszyfrowaną kluczem Nigori (pole `encrypted`). */
  readonly encrypted: boolean;
  /** Dla NIGORI pole zawiera `passphrase_type` (domyślnie IMPLICIT). */
  readonly passphraseType: number | undefined;
}

export function specificsInfo(specifics: Uint8Array): SpecificsInfo {
  const fields = readFields(specifics);
  const typeField = fields.find(
    (field) => field.number !== ENCRYPTED_FIELD && field.wireType === 2,
  );
  if (typeField === undefined) throw new ProtocolError('EntitySpecifics bez pola typu danych');
  const inner = typeField.value as Uint8Array;
  let encrypted = fields.some((field) => field.number === ENCRYPTED_FIELD);
  let passphraseType: number | undefined;
  if (typeField.number === DataTypeId.PASSWORDS) {
    // Hasła są zawsze szyfrowane wewnątrz PasswordSpecifics.encrypted.
    encrypted ||= readFields(inner).some((field) => field.number === ENCRYPTED_FIELD);
  }
  if (typeField.number === DataTypeId.NIGORI) {
    const passphrase = readFields(inner).find(
      (field) => field.number === NIGORI_PASSPHRASE_TYPE_FIELD,
    );
    passphraseType = passphrase === undefined ? PassphraseType.IMPLICIT : Number(passphrase.value);
  }
  return { dataTypeId: typeField.number, encrypted, passphraseType };
}

function varint(value: number): number[] {
  const bytes: number[] = [];
  let remaining = BigInt(value);
  do {
    let byte = Number(remaining & 0x7fn);
    remaining >>= 7n;
    if (remaining > 0n) byte |= 0x80;
    bytes.push(byte);
  } while (remaining > 0n);
  return bytes;
}

/** Funkcja zwraca EntitySpecifics z pustym polem typu (`AddDefaultFieldValue` w Chromium) — dla encji stałych i
nagrobków. */
export function defaultSpecifics(dataTypeId: number): Uint8Array {
  return Uint8Array.from([...varint((dataTypeId << 3) | 2), 0]);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
