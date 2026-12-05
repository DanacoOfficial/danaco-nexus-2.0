// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/config.ts
// Responsibility:   Implements config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { hostname } from "node:os";
import { keyPrefix } from "./streams.js";

export const ENVIRONMENT_VARIABLE = "DANACO_NEXUS_2_ENVIRONMENT";
export const SOCKET_VARIABLE = "DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET";
export const USERNAME_VARIABLE = "DANACO_NEXUS_2_EVENTS_VALKEY_USER";
export const PASSWORD_FILE_VARIABLE = "DANACO_NEXUS_2_EVENTS_VALKEY_PASSWORD_FILE";

export class SettingsError extends Error {}

/** Interfejs opisuje środowisko, gniazdo Valkey i dane konta ACL składnika. */
export interface EventBusSettings {
  readonly environment: string;
  readonly valkeySocket: string;
  readonly valkeyUsername: string | null;
  readonly valkeyPassword: string | null;
}

export function createSettings(input: {
  environment: string;
  valkeySocket: string;
  valkeyUsername?: string | null;
  valkeyPassword?: string | null;
}): EventBusSettings {
  keyPrefix(input.environment);
  return {
    environment: input.environment,
    valkeySocket: input.valkeySocket,
    valkeyUsername: input.valkeyUsername ?? null,
    valkeyPassword: input.valkeyPassword ?? null,
  };
}

/** Funkcja czyta hasło wyłącznie z pliku wskazanego zmienną, nigdy wprost ze zmiennej. */
export function settingsFromEnvironment(env: NodeJS.ProcessEnv = process.env): EventBusSettings {
  const missing = [ENVIRONMENT_VARIABLE, SOCKET_VARIABLE].filter((name) => !env[name]);
  if (missing.length > 0) throw new SettingsError(`brak zmiennych środowiska: ${missing.join(", ")}`);
  const passwordFile = env[PASSWORD_FILE_VARIABLE];
  return createSettings({
    environment: env[ENVIRONMENT_VARIABLE] as string,
    valkeySocket: env[SOCKET_VARIABLE] as string,
    valkeyUsername: env[USERNAME_VARIABLE] ?? null,
    valkeyPassword: passwordFile ? readFileSync(passwordFile, "utf-8").trim() : null,
  });
}

/** Funkcja zwraca nazwę konsumenta w grupie: `<host>-<pid>`. */
export function consumerName(): string {
  return `${hostname()}-${process.pid}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
