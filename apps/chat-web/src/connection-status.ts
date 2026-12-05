// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/connection-status.ts
// Responsibility:   Implements connection-status.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ConnectionState } from "./protocol/index.ts";

const LABELS: Record<ConnectionState, string> = {
  connecting: "Łączenie z czatem…",
  open: "Połączono",
  closed: "Brak połączenia z czatem",
};

export function statusLabel(state: ConnectionState): string {
  return LABELS[state];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
