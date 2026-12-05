// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/streams.ts
// Responsibility:   Implements streams.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Nazwy strumieni, strumieni martwych wpisów i kluczy deduplikacji z prefiksem środowiska.
 *
 * Produkcja nie ma prefiksu; `test` i `przedsionek` mają `test:` i `staging:` (zgodnie z ACL
 * instancji szyny), więc kod składnika jest we wszystkich środowiskach taki sam.
 */
export const KEY_PREFIXES: Readonly<Record<string, string>> = {
  produkcja: "",
  test: "test:",
  przedsionek: "staging:",
};
export const STREAM_ROOT = "nexus:events:";
export const DEAD_ROOT = "nexus:events:dead:";
export const DEDUP_ROOT = "nexus:dedup:";
export const RETENTION_SECONDS = 7 * 24 * 3600;
export const DEDUP_TTL_SECONDS = 8 * 24 * 3600;

export class UnknownEnvironmentError extends Error {}

export function keyPrefix(environment: string): string {
  const prefix = KEY_PREFIXES[environment];
  if (prefix === undefined || !Object.hasOwn(KEY_PREFIXES, environment)) {
    throw new UnknownEnvironmentError(
      `nieznane środowisko: '${environment}'; dozwolone: ${Object.keys(KEY_PREFIXES).join(", ")}`,
    );
  }
  return prefix;
}

export function streamName(environment: string, owner: string): string {
  return `${keyPrefix(environment)}${STREAM_ROOT}${owner}`;
}

export function deadStreamName(environment: string, group: string): string {
  return `${keyPrefix(environment)}${DEAD_ROOT}${group}`;
}

export function dedupKey(environment: string, group: string, eventId: string): string {
  return `${keyPrefix(environment)}${DEDUP_ROOT}${group}:${eventId}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
