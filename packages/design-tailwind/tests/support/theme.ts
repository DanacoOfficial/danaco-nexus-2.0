// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tailwind/tests/support/theme.ts
// Responsibility:   Implements theme.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "@tailwindcss/node";

const PACKAGE_ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const TOKENS_ROOT = join(PACKAGE_ROOT, "..", "design-tokens");
const TOKENS_CSS = join(TOKENS_ROOT, "dist", "css", "tokens.css");

export const THEME_CSS = readFileSync(join(PACKAGE_ROOT, "theme.css"), "utf8");

/** Buduje tokeny, jeśli wyjście generatora nie istnieje (czyste środowisko po `pnpm install`). */
export function ensureTokensBuilt(): string {
  if (!existsSync(TOKENS_CSS)) {
    execFileSync("pnpm", ["--filter", "@nexus/design-tokens", "build"], {
      cwd: TOKENS_ROOT,
      stdio: "pipe",
    });
  }
  return readFileSync(TOKENS_CSS, "utf8");
}

/** Funkcja zwraca nazwy zmiennych `--nx-*` zadeklarowanych w tokens.css. */
export function declaredTokenNames(tokensCss: string): Set<string> {
  return new Set([...tokensCss.matchAll(/^\s*(--nx-[\w-]+)\s*:/gm)].map((match) => match[1] ?? ""));
}

/** Nazwy zmiennych `--nx-*`, do których odwołuje się theme.css. */
export function referencedTokenNames(themeCss: string): Set<string> {
  return new Set([...themeCss.matchAll(/var\((--nx-[\w-]+)\)/g)].map((match) => match[1] ?? ""));
}

/** Kompiluje klasy tak jak aplikacja: pełny `tailwindcss` plus preset Nexusa. */
export async function compileClasses(classes: readonly string[]): Promise<string> {
  const compiler = await compile('@import "tailwindcss";\n@import "./theme.css";', {
    base: PACKAGE_ROOT,
    onDependency: () => undefined,
  });
  return compiler.build([...classes]);
}

/** Funkcja zwraca treść reguły dla klasy (bez wcięć), na przykład `background-color: var(--nx-app);`. */
export function ruleBody(css: string, selector: string): string {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`Brak reguły ${selector}`);
  return css
    .slice(css.indexOf("{", start) + 1, css.indexOf("}", start))
    .replace(/\s+/g, " ")
    .trim();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
