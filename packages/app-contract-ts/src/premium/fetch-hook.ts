// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/premium/fetch-hook.ts
// Responsibility:   Implements fetch-hook.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { EgressGuard } from "./guard.js";

let original: typeof fetch | undefined;

/**
 * Globalny `fetch` zamienia wyjątek przechwytywacza undici na ogólny `TypeError`,
 * dlatego w trybie `fail` naruszenie jest zgłaszane przed wysłaniem, z własnym typem błędu.
 */
export function installFetchGuard(guard: EgressGuard): void {
  uninstallFetchGuard();
  if (guard.mode !== "fail") {
    return;
  }
  const native = globalThis.fetch;
  original = native;
  globalThis.fetch = async (input, init) => {
    guard.check(input instanceof Request ? input.url : String(input));
    return native(input, init);
  };
}

export function uninstallFetchGuard(): void {
  if (original !== undefined) {
    globalThis.fetch = original;
    original = undefined;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
