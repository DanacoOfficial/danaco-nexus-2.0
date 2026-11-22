// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import type { ConnectionState } from "@nexus/chat-protocol";

const LABELS: Record<ConnectionState, string> = {
  connecting: "Łączenie z czatem…",
  open: "Połączono",
  closed: "Brak połączenia z czatem",
};

export function statusLabel(state: ConnectionState): string {
  return LABELS[state];
}
