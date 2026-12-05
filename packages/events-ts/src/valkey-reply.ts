// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/valkey-reply.ts
// Responsibility:   Implements valkey-reply.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Odczyt odpowiedzi Valkey (RESP2 jako tablice) w postaci wygodnej dla biblioteki. */
import type { Valkey } from "iovalkey";

export type StreamFields = Record<string, string>;
export interface StreamEntry {
  id: string;
  fields: StreamFields;
}

export function run(client: Valkey, ...command: (string | number)[]): Promise<unknown> {
  const [name, ...args] = command as [string, ...(string | number)[]];
  return client.call(name, ...args.map(String));
}

/** `["k1", v1, "k2", v2]` na obiekt; wartości zagnieżdżone zostają bez zmian. */
export function pairsToObject(flat: unknown): Record<string, unknown> {
  const items = (flat ?? []) as unknown[];
  const result: Record<string, unknown> = {};
  for (let i = 0; i + 1 < items.length; i += 2) result[String(items[i])] = items[i + 1];
  return result;
}

export function toEntry(raw: unknown): StreamEntry {
  const [id, fields] = raw as [string, string[] | null];
  return { id, fields: fields === null ? {} : (pairsToObject(fields) as StreamFields) };
}

export function toEntries(raw: unknown): StreamEntry[] {
  return ((raw ?? []) as unknown[]).map(toEntry);
}

/** Funkcja przekształca odpowiedź `XREADGROUP` (lista par `[strumień, wpisy]` albo `null` po upływie `BLOCK`) w
/** partie wpisów. */
export function toBatches(raw: unknown): { stream: string; entries: StreamEntry[] }[] {
  return ((raw ?? []) as [string, unknown][]).map(([stream, entries]) => ({ stream, entries: toEntries(entries) }));
}

export function isError(error: unknown, prefix: string): boolean {
  return error instanceof Error && error.message.startsWith(prefix);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
