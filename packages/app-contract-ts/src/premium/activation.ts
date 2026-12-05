// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/premium/activation.ts
// Responsibility:   Implements activation.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { EgressGuard } from "./guard.js";
import { installFetchGuard, uninstallFetchGuard } from "./fetch-hook.js";
import { loadTargets } from "./matcher.js";
import { modeFromEnvironment } from "./mode.js";
import { installUndiciGuard, uninstallUndiciGuard, type UndiciGlobals } from "./undici-hook.js";

export interface ActivationOptions {
  targetsFile: string;
  undici: UndiciGlobals;
  environment?: Readonly<Record<string, string | undefined>>;
}

export function activateEgressGuard(options: ActivationOptions): EgressGuard | undefined {
  const mode = modeFromEnvironment(options.environment);
  if (mode === "off") {
    return undefined;
  }
  const guard = new EgressGuard(loadTargets(options.targetsFile), mode);
  installUndiciGuard(guard, options.undici);
  installFetchGuard(guard);
  return guard;
}

export function deactivateEgressGuard(): void {
  uninstallFetchGuard();
  uninstallUndiciGuard();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
