// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/module.ts
// Responsibility:   Implements module.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { THEMES, type Theme } from "../index.ts";
import { cssVariableName, type ResolvedToken, type TokenSet } from "./types.ts";

const HEADER =
  "/* Plik generowany z tokens/ pakietu @nexus/design-tokens. Nie edytować ręcznie. */";

export function camelCaseKey(path: readonly string[]): string {
  return path
    .join("-")
    .replace(/-([a-z0-9])/g, (_match: string, char: string) => char.toUpperCase());
}

function keyed(tokens: readonly ResolvedToken[], owner: string): Map<string, ResolvedToken> {
  const result = new Map<string, ResolvedToken>();
  for (const token of tokens) {
    const key = camelCaseKey(token.path);
    if (result.has(key)) throw new Error(`${owner}: powtórzony klucz ${key}`);
    result.set(key, token);
  }
  return result;
}

function literal(entries: ReadonlyMap<string, ResolvedToken>, indent: string): string {
  return [...entries]
    .map(([key, token]) => `${indent}${JSON.stringify(key)}: ${JSON.stringify(token.value)},`)
    .join("\n");
}

function declaration(name: string, entries: ReadonlyMap<string, ResolvedToken>): string {
  const fields = [...entries.keys()].map((key) => `  readonly ${JSON.stringify(key)}: string;`);
  return `export interface ${name} {\n${fields.join("\n")}\n}`;
}

function themeEntries(set: TokenSet): Map<Theme, Map<string, ResolvedToken>> {
  return new Map(THEMES.map((theme) => [theme, keyed(set.themes[theme], theme)]));
}

/** Funkcja zwraca moduł ESM z wartościami tokenów po rozwiązaniu odwołań i nazwami zmiennych CSS. */
export function formatModule(set: TokenSet): string {
  const core = keyed(set.core, "core");
  const themes = themeEntries(set);
  const light = themes.get("light") ?? new Map<string, ResolvedToken>();
  const themeBlocks = THEMES.map(
    (theme) => `  ${theme}: {\n${literal(themes.get(theme) ?? new Map(), "    ")}\n  },`,
  ).join("\n");
  const variables = [...core, ...light]
    .map(
      ([key, token]) =>
        `  ${JSON.stringify(key)}: ${JSON.stringify(`var(${cssVariableName(token.path)})`)},`,
    )
    .join("\n");
  return `${HEADER}
export const themeNames = ${JSON.stringify(THEMES)};

export const core = {
${literal(core, "  ")}
};

export const themes = {
${themeBlocks}
};

export const cssVariables = {
${variables}
};
`;
}

/** Funkcja zwraca deklaracje typów do `formatModule`. */
export function formatModuleDeclarations(set: TokenSet): string {
  const core = keyed(set.core, "core");
  const themes = themeEntries(set);
  const light = themes.get("light") ?? new Map<string, ResolvedToken>();
  return `${HEADER}
export declare const themeNames: ${JSON.stringify(THEMES)
    .replace("[", "readonly [")
    .replaceAll(",", ", ")};
export type ThemeName = (typeof themeNames)[number];

${declaration("CoreTokens", core)}

${declaration("ThemeTokens", light)}

export declare const core: CoreTokens;
export declare const themes: Readonly<Record<ThemeName, ThemeTokens>>;
export declare const cssVariables: Readonly<Record<keyof CoreTokens | keyof ThemeTokens, string>>;
`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
