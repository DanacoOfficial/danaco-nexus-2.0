// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/load.ts
// Responsibility:   Implements load.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import StyleDictionary from "style-dictionary";
import type { TransformedToken } from "style-dictionary/types";
import { THEMES, type Theme } from "../index.ts";
import { toCss } from "./values.ts";
import type { ResolvedToken, TokenSet } from "./types.ts";

const THEME_FILE_MARKER = "/themes/";
const TRACKING_SUFFIX = "-tracking";

interface Classified {
  readonly token: ResolvedToken;
  readonly fromTheme: boolean;
}

function toResolved(token: TransformedToken): ResolvedToken {
  const type = String(token.$type);
  const context = token.path.join(".");
  return {
    path: token.path,
    type,
    value: toCss(type, token.$value, token.original.$value, false, context),
    reference: toCss(type, token.$value, token.original.$value, true, context),
  };
}

/** Odstęp liter stylu tekstu jest osobną zmienną CSS (`…-tracking`), bo nie mieści się w skrócie `font`. */
function trackingToken(token: TransformedToken): ResolvedToken {
  const spacing = (token.$value as Record<string, unknown>)["letterSpacing"];
  const original = (token.original.$value as Record<string, unknown>)["letterSpacing"];
  const path = [...token.path.slice(0, -1), `${token.path.at(-1) ?? ""}${TRACKING_SUFFIX}`];
  const context = path.join(".");
  return {
    path,
    type: "string",
    value: toCss("string", spacing, original, false, context),
    reference: toCss("string", spacing, original, true, context),
  };
}

function classify(tokens: readonly TransformedToken[]): Classified[] {
  return tokens.flatMap((token) => {
    const fromTheme = token.filePath.includes(THEME_FILE_MARKER);
    const resolved = [toResolved(token)];
    if (token.$type === "typography") resolved.push(trackingToken(token));
    return resolved.map((item) => ({ token: item, fromTheme }));
  });
}

async function loadTheme(sourceDir: string, theme: Theme): Promise<Classified[]> {
  const dictionary = new StyleDictionary({
    source: [
      `${sourceDir}/base/*.json`,
      `${sourceDir}/brand/*.json`,
      `${sourceDir}/themes/${theme}.json`,
    ],
    usesDtcg: true,
    log: { verbosity: "silent", warnings: "disabled" },
    platforms: { resolved: { transforms: [] } },
  });
  const platform = await dictionary.getPlatformTokens("resolved");
  return classify(platform.allTokens);
}

/**
 * Wczytuje źródła DTCG z `sourceDir` (`base/`, `brand/`, `themes/<motyw>.json`) i rozwiązuje odwołania
 * Style Dictionary osobno dla każdego motywu, bo role semantyczne mają w motywach te same nazwy.
 */
export async function loadTokenSet(sourceDir: string): Promise<TokenSet> {
  const themes: Partial<Record<Theme, ResolvedToken[]>> = {};
  let core: ResolvedToken[] = [];
  for (const theme of THEMES) {
    const classified = await loadTheme(sourceDir, theme);
    themes[theme] = classified.filter((item) => item.fromTheme).map((item) => item.token);
    if (theme === THEMES[0]) {
      core = classified.filter((item) => !item.fromTheme).map((item) => item.token);
    }
  }
  return { core, themes: themes as Record<Theme, ResolvedToken[]> };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
