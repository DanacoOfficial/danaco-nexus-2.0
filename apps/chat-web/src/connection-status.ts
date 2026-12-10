// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/connection-status.ts
// Responsibility:   Implements connection-status.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { LiveStatus } from "./live/live-hub.ts";

/** Funkcja zwraca komunikat o połączeniu z brokerem albo `undefined`, gdy połączenie działa. */
export function connectionMessage(status: LiveStatus): string | undefined {
  if (status.state === "open") return undefined;
  if (status.closeCode === 4403) return "Konto ma zablokowany dostęp do czatu. Skontaktuj się z pomocą Nexus.";
  if (status.closeCode === 4401) return "Sesja wygasła. Zaloguj się ponownie.";
  if (status.state === "connecting") return "Łączenie z czatem…";
  return "Brak połączenia z czatem. Nowe wiadomości pojawią się po ponownym połączeniu.";
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
