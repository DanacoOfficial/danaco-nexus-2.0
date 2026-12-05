// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/json.ts
// Responsibility:   Implements json.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { THEMES } from "../index.ts";
import { cssVariableName, type ResolvedToken, type TokenSet } from "./types.ts";

function byVariable(tokens: readonly ResolvedToken[]): Record<string, string> {
  return Object.fromEntries(tokens.map((token) => [cssVariableName(token.path), token.value]));
}

/** Funkcja zwraca wartości po rozwiązaniu odwołań, kluczowane nazwami zmiennych CSS (`--nx-…`). */
export function formatResolvedJson(set: TokenSet): string {
  const themes = Object.fromEntries(THEMES.map((theme) => [theme, byVariable(set.themes[theme])]));
  return `${JSON.stringify({ core: byVariable(set.core), themes }, null, 2)}\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
