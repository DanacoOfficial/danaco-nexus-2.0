// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/build.ts
// Responsibility:   Implements build.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { THEMES } from "../index.ts";
import { formatChromiumHeader } from "./chromium.ts";
import { formatCompatCss, loadCompatLayers, type CompatLayer } from "./compat.ts";
import { formatThemeCss, formatTokensCss } from "./css.ts";
import { formatResolvedJson } from "./json.ts";
import { formatModule, formatModuleDeclarations } from "./module.ts";
import { loadTokenSet } from "./load.ts";
import type { TokenSet } from "./types.ts";

/** Funkcja zwraca ścieżki plików wynikowych względem katalogu `dist/` i ich treść. */
export function renderOutputs(
  set: TokenSet,
  compatLayers: readonly CompatLayer[],
): Map<string, string> {
  const outputs = new Map<string, string>([
    ["css/tokens.css", formatTokensCss(set)],
    ["js/tokens.js", formatModule(set)],
    ["js/tokens.d.ts", formatModuleDeclarations(set)],
    ["json/tokens.resolved.json", formatResolvedJson(set)],
    ["chromium/nexus_theme_tokens.h", formatChromiumHeader(set)],
    ["chromium/nexus_tokens.css", formatTokensCss(set)],
  ]);
  for (const theme of THEMES) outputs.set(`css/themes/${theme}.css`, formatThemeCss(theme, set));
  for (const layer of compatLayers) {
    outputs.set(`css/compat/${layer.name}.css`, formatCompatCss(layer, set));
  }
  return outputs;
}

/**
 * Buduje wszystkie wyjścia pakietu z `sourceDir` (mapy zgodności z `compatDir`) do `outputDir`;
 * zwraca ścieżki zapisanych plików.
 */
export async function buildTokens(
  sourceDir: string,
  outputDir: string,
  compatDir: string,
): Promise<string[]> {
  const outputs = renderOutputs(await loadTokenSet(sourceDir), await loadCompatLayers(compatDir));
  for (const [relative, content] of outputs) {
    const target = join(outputDir, relative);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, content);
  }
  return [...outputs.keys()];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
