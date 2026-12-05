// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/connection.ts
// Responsibility:   Implements connection.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Valkey } from "iovalkey";
import type { EventBusSettings } from "./config.js";

export const DEFAULT_COMMAND_TIMEOUT_MS = 15_000;
const RETRY_STEP_MS = 200;
const RETRY_MAX_MS = 2_000;

/** Funkcja zwraca klienta Valkey przez gniazdo uniksowe.
 *
 * Polecenia przy zerwanym połączeniu kończą się błędem po pierwszej próbie ponowienia, a
 * wysłane bez odpowiedzi nie są ponawiane automatycznie: o ponowieniu decyduje przekaźnik
 * albo konsument. Limit czasu polecenia musi być dłuższy niż `BLOCK` odczytu grupy.
 */
export function connect(settings: EventBusSettings, commandTimeoutMs = DEFAULT_COMMAND_TIMEOUT_MS): Valkey {
  return new Valkey({
    path: settings.valkeySocket,
    ...(settings.valkeyUsername === null ? {} : { username: settings.valkeyUsername }),
    ...(settings.valkeyPassword === null ? {} : { password: settings.valkeyPassword }),
    commandTimeout: commandTimeoutMs,
    maxRetriesPerRequest: 1,
    autoResendUnfulfilledCommands: false,
    retryStrategy: (attempt) => Math.min(attempt * RETRY_STEP_MS, RETRY_MAX_MS),
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
