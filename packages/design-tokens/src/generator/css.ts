// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/css.ts
// Responsibility:   Implements css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { THEMES, type Theme } from "../index.ts";
import { cssVariableName, type ResolvedToken, type TokenSet } from "./types.ts";

const HEADER =
  "/* Plik generowany z tokens/ pakietu @nexus/design-tokens. Nie edytować ręcznie. */";

/** Motywy ciemne dla `color-scheme`, żeby pola formularzy i paski przewijania zmieniały wygląd razem z motywem. */
const DARK_THEMES: readonly Theme[] = ["dark", "amoled"];

export function declarations(tokens: readonly ResolvedToken[], indent: string): string {
  return tokens
    .map((token) => `${indent}${cssVariableName(token.path)}: ${token.reference};`)
    .join("\n");
}

function colorScheme(theme: Theme): string {
  return DARK_THEMES.includes(theme) ? "dark" : "light";
}

function themeBlock(theme: Theme, tokens: readonly ResolvedToken[]): string {
  return `[data-theme="${theme}"] {\n  color-scheme: ${colorScheme(theme)};\n${declarations(tokens, "  ")}\n}`;
}

/** Czasy, które zerują `prefers-reduced-motion: reduce` i atrybut `data-reduced-motion="true"`. */
function motionDurations(core: readonly ResolvedToken[]): ResolvedToken[] {
  return core.filter(
    (token) =>
      token.path[0] === "duration" || (token.path[0] === "stagger" && token.path[1] === "step"),
  );
}

function reducedMotionDeclarations(core: readonly ResolvedToken[], indent: string): string {
  return motionDurations(core)
    .map((token) => `${indent}${cssVariableName(token.path)}: 0ms;`)
    .join("\n");
}

/**
 * Funkcja zwraca jeden arkusz dla wszystkich motywów:
 * `:root` (tokeny wspólne i motyw jasny), `prefers-color-scheme: dark` bez atrybutu `data-theme`,
 * `[data-theme]` dla motywu wybranego jawnie oraz wyzerowane czasy ruchu przy ograniczonym ruchu.
 */
export function formatTokensCss(set: TokenSet): string {
  const blocks = [
    HEADER,
    `:root {\n  color-scheme: light;\n${declarations(set.core, "  ")}\n${declarations(set.themes.light, "  ")}\n}`,
    `@media (prefers-color-scheme: dark) {\n  :root:not([data-theme]) {\n    color-scheme: dark;\n${declarations(set.themes.dark, "    ")}\n  }\n}`,
    ...THEMES.map((theme) => themeBlock(theme, set.themes[theme])),
    `@media (prefers-reduced-motion: reduce) {\n  :root {\n${reducedMotionDeclarations(set.core, "    ")}\n  }\n}`,
    `:root[data-reduced-motion="true"] {\n${reducedMotionDeclarations(set.core, "  ")}\n}`,
  ];
  return `${blocks.join("\n\n")}\n`;
}

/** Arkusz jednego motywu do wczytania obok `tokens.css`, gdy aplikacja wybiera motyw jawnie. */
export function formatThemeCss(theme: Theme, set: TokenSet): string {
  return `${HEADER}\n${themeBlock(theme, set.themes[theme])}\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
