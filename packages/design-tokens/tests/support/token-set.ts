// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/support/token-set.ts
// Responsibility:   Implements token-set.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { join } from "node:path";
import { loadTokenSet } from "../../src/generator/load.ts";
import type { ResolvedToken, TokenSet } from "../../src/generator/types.ts";
import { cssVariableName } from "../../src/generator/types.ts";

export const SOURCE_DIR = join(import.meta.dirname, "..", "..", "tokens");
export const COMPAT_DIR = join(import.meta.dirname, "..", "..", "compat");

let cached: Promise<TokenSet> | undefined;

export function tokenSet(): Promise<TokenSet> {
  cached ??= loadTokenSet(SOURCE_DIR);
  return cached;
}

/** Rozwiązane wartości tokenów kluczowane nazwą zmiennej CSS. */
export function valuesByVariable(tokens: readonly ResolvedToken[]): Map<string, string> {
  return new Map(tokens.map((token) => [cssVariableName(token.path), token.value]));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
