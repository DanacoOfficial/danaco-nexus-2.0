// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/monitoring.ts
// Responsibility:   Implements monitoring.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Odczyt stanu grup i strumieni do metryk i kontroli gotowości.
 *
 * Konto składnika ma w ACL tylko `XPENDING` i `XINFO STREAM|GROUPS` (`MEMORY USAGE` jest poza
 * zestawem), dlatego opóźnienie liczy się z identyfikatorów wpisów, a brak uprawnienia do
 * rozmiaru strumienia pomija próbkę zamiast przerywać odczyt.
 */
import type { Valkey } from "iovalkey";
import type { Metrics } from "./metrics.js";
import { pairsToObject, run } from "./valkey-reply.js";

/** Funkcja zwraca wiek wpisu obliczony z milisekund w jego identyfikatorze. */
export function entryAgeSeconds(entryId: string, nowSeconds: number): number {
  const milliseconds = Number((entryId.split("-", 1)[0] as string));
  return Math.max(nowSeconds - milliseconds / 1000, 0);
}

async function groupRow(valkey: Valkey, stream: string, group: string): Promise<Record<string, unknown> | null> {
  let rows: unknown;
  try {
    rows = await run(valkey, "XINFO", "GROUPS", stream);
  } catch (error) {
    if (error instanceof Error && error.name === "ReplyError") return null;
    throw error;
  }
  const parsed = (rows as unknown[]).map(pairsToObject);
  return parsed.find((row) => row["name"] === group) ?? null;
}

async function oldestPendingId(valkey: Valkey, stream: string, group: string): Promise<string | null> {
  const summary = (await run(valkey, "XPENDING", stream, group)) as [number, string | null];
  return summary[0] > 0 ? summary[1] : null;
}

/** Ostatni dostarczony wpis albo, gdy grupa nic nie czytała, pierwszy wpis strumienia. */
async function undeliveredAnchor(valkey: Valkey, stream: string, row: Record<string, unknown>): Promise<string> {
  const last = String(row["last-delivered-id"]);
  if (last !== "0-0") return last;
  const info = pairsToObject(await run(valkey, "XINFO", "STREAM", stream));
  const first = info["first-entry"] as [string, unknown] | null | undefined;
  return first ? first[0] : last;
}

/** Funkcja zwraca liczbę wpisów niepotwierdzonych i wiek najstarszego z nich albo niedostarczonego. */
export async function streamGroupState(
  valkey: Valkey,
  stream: string,
  group: string,
  nowSeconds: number,
): Promise<[number, number]> {
  const row = await groupRow(valkey, stream, group);
  if (row === null) return [0, 0];
  const pending = Number(row["pending"]);
  const ages: number[] = [];
  const oldest = pending > 0 ? await oldestPendingId(valkey, stream, group) : null;
  if (oldest) ages.push(entryAgeSeconds(oldest, nowSeconds));
  if (Number(row["lag"] ?? 0) > 0) {
    ages.push(entryAgeSeconds(await undeliveredAnchor(valkey, stream, row), nowSeconds));
  }
  return [pending, Math.max(0, ...ages)];
}

export async function refreshGroupMetrics(
  valkey: Valkey,
  metrics: Metrics,
  group: string,
  streams: readonly string[],
): Promise<void> {
  const now = Date.now() / 1000;
  let pending = 0;
  let lag = 0;
  for (const stream of streams) {
    const [streamPending, streamLag] = await streamGroupState(valkey, stream, group, now);
    pending += streamPending;
    lag = Math.max(lag, streamLag);
    await recordStreamBytes(valkey, metrics, stream);
  }
  metrics.setPending(group, pending);
  metrics.setLag(group, lag);
}

async function recordStreamBytes(valkey: Valkey, metrics: Metrics, stream: string): Promise<void> {
  let size: unknown;
  try {
    size = await run(valkey, "MEMORY", "USAGE", stream);
  } catch (error) {
    if (error instanceof Error && error.name === "ReplyError") return;
    throw error;
  }
  if (size !== null) metrics.setStreamBytes(stream, Number(size));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
