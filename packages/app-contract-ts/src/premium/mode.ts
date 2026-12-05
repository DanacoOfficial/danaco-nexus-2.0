// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/premium/mode.ts
// Responsibility:   Implements mode.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const ENVIRONMENT_VARIABLE = "DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD";

export type GuardMode = "off" | "warn" | "fail";

const MODES: readonly GuardMode[] = ["off", "warn", "fail"];

export function modeFromEnvironment(
  environment: Readonly<Record<string, string | undefined>> = process.env,
): GuardMode {
  const value = (environment[ENVIRONMENT_VARIABLE] ?? "off").trim().toLowerCase();
  const mode = MODES.find((candidate) => candidate === value);
  if (mode === undefined) {
    throw new Error(`${ENVIRONMENT_VARIABLE}=${JSON.stringify(value)}: dozwolone wartości to ${MODES.join(", ")}`);
  }
  return mode;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
