// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/compat.ts
// Responsibility:   Implements compat.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { declarations } from "./css.ts";
import { CSS_PREFIX, type TokenSet } from "./types.ts";

const HEADER =
  "/* Warstwa zgodności generowana z compat/ pakietu @nexus/design-tokens. Nie edytować ręcznie. Aliasy starych nazw na czas migracji; usuwane w wersji 2.0.0. */";

const NEW_PREFIX = `--${CSS_PREFIX}-`;

export interface CompatLayerSpec {
  /** Pole zawiera nazwę pliku mapy (`compat/<name>.json`) i arkusza (`css/compat/<name>.css`). */
  readonly name: string;
  /** Pole zawiera dodatkowe selektory motywu ciemnego obowiązujące w starej aplikacji, poza `[data-theme]`. */
  readonly darkSelectors: readonly string[];
}

export interface CompatLayer extends CompatLayerSpec {
  /** Stara zmienna CSS — nowa zmienna `--nx-*`. */
  readonly aliases: Readonly<Record<string, string>>;
}

export const COMPAT_LAYER_SPECS: readonly CompatLayerSpec[] = [
  { name: "nexus-ai", darkSelectors: [".dark"] },
  { name: "nexus-mail", darkSelectors: ['[data-theme="midnight"]'] },
];

function parseAliases(name: string, text: string): Record<string, string> {
  const parsed: unknown = JSON.parse(text);
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
    throw new Error(`compat/${name}.json: oczekiwano obiektu stara nazwa -> nowa nazwa`);
  }
  const aliases: Record<string, string> = {};
  for (const [legacy, current] of Object.entries(parsed)) {
    if (!legacy.startsWith("--") || legacy.startsWith(NEW_PREFIX)) {
      throw new Error(`compat/${name}.json: ${legacy} nie jest starą nazwą zmiennej`);
    }
    if (typeof current !== "string" || !current.startsWith(NEW_PREFIX)) {
      throw new Error(`compat/${name}.json: ${legacy} musi wskazywać zmienną ${NEW_PREFIX}*`);
    }
    aliases[legacy] = current;
  }
  return aliases;
}

export async function loadCompatLayers(compatDir: string): Promise<CompatLayer[]> {
  return Promise.all(
    COMPAT_LAYER_SPECS.map(async (spec) => ({
      ...spec,
      aliases: parseAliases(
        spec.name,
        await readFile(join(compatDir, `${spec.name}.json`), "utf8"),
      ),
    })),
  );
}

/**
 * Aliasy w każdym zakresie motywu (`:root`, `[data-theme]`, selektory starej aplikacji), żeby
 * zmienna pochodna była liczona z wartości `--nx-*` tego samego elementu, a nie tylko z `:root`.
 */
export function formatCompatCss(layer: CompatLayer, set: TokenSet): string {
  const scope = [":root", "[data-theme]", ...layer.darkSelectors].join(",\n");
  const aliases = Object.entries(layer.aliases)
    .map(([legacy, current]) => `  ${legacy}: var(${current});`)
    .join("\n");
  const blocks = [HEADER, `${scope} {\n${aliases}\n}`];
  if (layer.darkSelectors.length > 0) {
    const dark = declarations(set.themes.dark, "  ");
    blocks.push(`${layer.darkSelectors.join(",\n")} {\n  color-scheme: dark;\n${dark}\n}`);
  }
  return `${blocks.join("\n\n")}\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
