// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/health.ts
// Responsibility:   Implements health.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Wkład szyny do `/health/ready?rodzaj=ciezka`: łączność z Valkey, wiek outboksu, opóźnienie grup. */
import type { Valkey } from "iovalkey";
import type { Consumer } from "./consumer.js";
import { streamGroupState } from "./monitoring.js";
import { oldestPendingSeconds } from "./relay.js";
import type { SqlExecutor } from "./sql.js";

export const WARNING_SECONDS = 300;
export const ERROR_SECONDS = 1800;
export type Level = "ok" | "warning" | "error";
const RANK: Record<Level, number> = { ok: 0, warning: 1, error: 2 };

export interface BusReport {
  status: Level;
  valkey: boolean;
  outbox_oldest_seconds?: number;
  group_lag_seconds?: Record<string, number>;
}

export function levelFor(seconds: number): Level {
  if (seconds > ERROR_SECONDS) return "error";
  return seconds > WARNING_SECONDS ? "warning" : "ok";
}

/** Funkcja zwraca stan szyny z poziomem `ok`, `warning` albo `error` (progi z `nexus-doctor`: 5 i 30 minut). */
export async function checkBus(
  valkey: Valkey,
  database: SqlExecutor | null,
  consumers: readonly Consumer[] = [],
): Promise<BusReport> {
  try {
    await valkey.ping();
  } catch {
    return { status: "error", valkey: false };
  }
  const report: BusReport = { status: "ok", valkey: true };
  const levels: Level[] = ["ok"];
  if (database !== null) {
    const age = await oldestPendingSeconds(database);
    report.outbox_oldest_seconds = age;
    levels.push(levelFor(age));
  }
  const now = Date.now() / 1000;
  const lags: Record<string, number> = {};
  for (const consumer of consumers) {
    let lag = 0;
    for (const stream of consumer.streams) {
      lag = Math.max(lag, (await streamGroupState(valkey, stream, consumer.group, now))[1]);
    }
    lags[consumer.group] = lag;
    levels.push(levelFor(lag));
  }
  report.group_lag_seconds = lags;
  report.status = levels.reduce((worst, level) => (RANK[level] > RANK[worst] ? level : worst));
  return report;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
