// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-styles/src/generator/component-css.ts
// Responsibility:   Implements component-css.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

/** Pliki, które muszą stać przed resztą: reguły wspólne i definicje animacji. */
const LEADING_FILES = ["base", "motion"] as const;

export function readCssSources(sourceDir: string): Map<string, string> {
  const names = readdirSync(sourceDir)
    .filter((file) => file.endsWith(".css"))
    .map((file) => file.slice(0, -".css".length))
    .sort();
  const leading = LEADING_FILES.filter((name) => names.includes(name));
  const ordered = [...leading, ...names.filter((name) => !leading.some((lead) => lead === name))];
  return new Map(
    ordered.map((name) => [name, readFileSync(join(sourceDir, `${name}.css`), "utf8")]),
  );
}

export function renderComponentCssModule(sources: ReadonlyMap<string, string>): string {
  const entries = [...sources].map(
    ([name, css]) => `  ${JSON.stringify(name)}: ${JSON.stringify(css)},`,
  );
  return [
    "// Plik generowany poleceniem `pnpm generate` z src/*.css. Nie edytować ręcznie.",
    "export const componentCss = {",
    ...entries,
    "} as const;",
    "",
    "export type ComponentStyleName = keyof typeof componentCss;",
    "",
  ].join("\n");
}

export function writeComponentCssModule(packageDir: string): string {
  const sources = readCssSources(join(packageDir, "src"));
  const target = join(packageDir, "src", "generated", "component-css.ts");
  mkdirSync(join(packageDir, "src", "generated"), { recursive: true });
  writeFileSync(target, renderComponentCssModule(sources));
  return target;
}

export function writeCssFiles(packageDir: string): string[] {
  const sources = readCssSources(join(packageDir, "src"));
  const outputDir = join(packageDir, "dist");
  mkdirSync(outputDir, { recursive: true });
  const written: string[] = [];
  for (const [name, css] of sources) {
    const target = join(outputDir, `${name}.css`);
    writeFileSync(target, css);
    written.push(target);
  }
  const bundle = join(outputDir, "styles.css");
  writeFileSync(bundle, [...sources.values()].join("\n"));
  written.push(bundle);
  return written;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
