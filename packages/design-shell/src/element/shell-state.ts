// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/shell-state.ts
// Responsibility:   Implements shell-state.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
