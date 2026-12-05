// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/chromium.ts
// Responsibility:   Implements chromium.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { THEMES, type Theme } from "../index.ts";
import type { ResolvedToken, TokenSet } from "./types.ts";

function cppIdentifier(path: readonly string[]): string {
  return path.join("_").replaceAll("-", "_");
}

function colorTokens(tokens: readonly ResolvedToken[]): ResolvedToken[] {
  return tokens.filter((token) => token.type === "color");
}

function toSkColor(token: ResolvedToken): string {
  const digits = token.value.slice(1);
  if (!token.value.startsWith("#") || !/^[0-9a-f]{6}([0-9a-f]{2})?$/i.test(digits)) {
    throw new Error(`${token.path.join(".")}: kolor Chromium wymaga #rrggbb lub #rrggbbaa`);
  }
  const alpha = digits.length === 8 ? digits.slice(6, 8) : "FF";
  const [red, green, blue] = [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4, 6)];
  return `SkColorSetARGB(0x${alpha.toUpperCase()}, 0x${red.toUpperCase()}, 0x${green.toUpperCase()}, 0x${blue.toUpperCase()})`;
}

function constantName(theme: Theme): string {
  return `k${theme.charAt(0).toUpperCase()}${theme.slice(1)}Theme`;
}

function assertSameRoles(set: TokenSet, expected: string): void {
  for (const theme of THEMES) {
    const names = colorTokens(set.themes[theme])
      .map((token) => cppIdentifier(token.path))
      .join();
    if (names !== expected)
      throw new Error(`Motyw ${theme} ma inny zestaw kolorów niż ${THEMES[0]}`);
  }
}

/**
 * Funkcja zwraca nagłówek C++ z kolorami ról semantycznych każdego motywu dla miksera kolorów Chromium.
 * Struktura ma jedno pole na rolę, więc brak roli w którymkolwiek motywie przerywa generowanie.
 */
export function formatChromiumHeader(set: TokenSet): string {
  const fields = colorTokens(set.themes.light).map((token) => cppIdentifier(token.path));
  assertSameRoles(set, fields.join());
  const instances = THEMES.map((theme) => {
    const values = colorTokens(set.themes[theme])
      .map((token) => `    .${cppIdentifier(token.path)} = ${toSkColor(token)},`)
      .join("\n");
    return `inline constexpr ThemeColors ${constantName(theme)} = {\n${values}\n};`;
  }).join("\n\n");
  return `// Plik generowany z tokens/ pakietu @nexus/design-tokens. Nie edytować ręcznie.
#ifndef DANACO_NEXUS_2_BROWSER_UI_COLOR_NEXUS_THEME_TOKENS_H_
#define DANACO_NEXUS_2_BROWSER_UI_COLOR_NEXUS_THEME_TOKENS_H_

#include "third_party/skia/include/core/SkColor.h"

namespace nexus::tokens {

struct ThemeColors {
${fields.map((field) => `  SkColor ${field};`).join("\n")}
};

${instances}

}  // namespace nexus::tokens

#endif  // DANACO_NEXUS_2_BROWSER_UI_COLOR_NEXUS_THEME_TOKENS_H_
`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
