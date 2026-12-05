// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import type { ShellState } from "../core/index.ts";

/** Czas, po którym komunikat w pasku znika. */
export const NOTICE_MS = 6000;
export const EMPTY_STATE: ShellState = {
  status: "loading",
  context: null,
  cached: null,
  problem: null,
  sessionExpired: null,
  fetchedAt: null,
};

export function nullableNumber(value: string | null): number | null {
  if (value === null || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}
