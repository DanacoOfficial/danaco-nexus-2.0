// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/protocol/reconnect.ts
// Responsibility:   Implements reconnect.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const RESTART_CLOSE_CODE = 1012;
export const SESSION_REJECTED_CLOSE_CODES: ReadonlySet<number> = new Set([4401, 4403]);

const RESTART_MAX_DELAY_MS = 2000;
const BASE_DELAY_MS = 1000;
const MAX_DELAY_MS = 30_000;

/** Po restarcie procesu klient wraca od razu z losowym opóźnieniem 0-2 s; w pozostałych przypadkach opóźnienie rośnie wykładniczo z rozrzutem. */
export function reconnectDelay(code: number, attempt: number, random: () => number): number {
  if (code === RESTART_CLOSE_CODE) {
    return random() * RESTART_MAX_DELAY_MS;
  }
  const ceiling = Math.min(MAX_DELAY_MS, BASE_DELAY_MS * 2 ** attempt);
  return ceiling / 2 + (random() * ceiling) / 2;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
