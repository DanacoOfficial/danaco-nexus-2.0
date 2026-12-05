// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tailwind/tests/theme.test.ts
// Responsibility:   Implements theme.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { beforeAll, describe, expect, it } from "vitest";
import {
  THEME_CSS,
  compileClasses,
  declaredTokenNames,
  ensureTokensBuilt,
  referencedTokenNames,
  ruleBody,
} from "./support/theme.ts";

/** Tokeny bez odpowiednika w przestrzeniach nazw motywu Tailwinda; używa się ich przez `var(--nx-*)`. */
const UNMAPPED_PREFIXES = [
  "--nx-border-",
  "--nx-breakpoint-",
  "--nx-control-",
  "--nx-delay-",
  "--nx-distance-",
  "--nx-duration-",
  "--nx-easing-",
  "--nx-font-letter-spacing-",
  "--nx-font-line-height-",
  "--nx-font-numeric-",
  "--nx-gesture-",
  "--nx-icon-",
  "--nx-layout-menu-min",
  "--nx-layout-topbar",
  "--nx-scale-",
  "--nx-space-0",
  "--nx-space-1",
  "--nx-space-2",
  "--nx-space-3",
  "--nx-space-4",
  "--nx-space-5",
  "--nx-space-6",
  "--nx-space-8",
  "--nx-space-10",
  "--nx-space-12",
  "--nx-space-16",
  "--nx-space-20",
  "--nx-space-24",
  "--nx-space-32",
  "--nx-spring-",
  "--nx-stagger-",
];

let tokenNames: Set<string>;

beforeAll(() => {
  tokenNames = declaredTokenNames(ensureTokensBuilt());
}, 120_000);

describe("mapowanie tokenów", () => {
  it("odwołuje się wyłącznie do zmiennych zadeklarowanych w tokens.css", () => {
    const missing = [...referencedTokenNames(THEME_CSS)].filter((name) => !tokenNames.has(name));
    expect(missing).toEqual([]);
  });

  it("pokrywa każdy token, który ma odpowiednik w motywie Tailwinda", () => {
    const referenced = referencedTokenNames(THEME_CSS);
    const uncovered = [...tokenNames].filter(
      (name) =>
        !referenced.has(name) && !UNMAPPED_PREFIXES.some((prefix) => name.startsWith(prefix)),
    );
    expect(uncovered).toEqual([]);
  });

  it("nie zostawia nieużywanych wyjątków na liście tokenów bez odpowiednika", () => {
    const stale = UNMAPPED_PREFIXES.filter(
      (prefix) => ![...tokenNames].some((name) => name.startsWith(prefix)),
    );
    expect(stale).toEqual([]);
  });

  it("buduje skalę odstępów z jednostki bazowej, więc p-N daje --nx-space-N", () => {
    const tokensCss = ensureTokensBuilt();
    const pixels = (name: string) =>
      Number(new RegExp(`${name}:\\s*([\\d.]+)px;`).exec(tokensCss)?.[1]);
    const unit = pixels("--nx-space-1");
    expect(THEME_CSS).toContain("--spacing: var(--nx-space-1);");
    for (const step of [2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32]) {
      const name = `--nx-space-${String(step)}`;
      expect(pixels(name), name).toBe(unit * step);
    }
    expect(pixels("--nx-space-0-5")).toBe(unit / 2);
  });

  it("zapisuje punkty przerwania tak samo jak tokeny", () => {
    const tokensCss = ensureTokensBuilt();
    for (const size of ["sm", "md", "lg", "xl", "2xl"]) {
      const token = new RegExp(`--nx-breakpoint-${size}:\\s*(\\d+px);`).exec(tokensCss)?.[1];
      const preset = new RegExp(`--breakpoint-${size}:\\s*(\\d+px);`).exec(THEME_CSS)?.[1];
      expect(preset, `punkt przerwania ${size}`).toBe(token);
    }
  });
});

describe("klasy Tailwinda", () => {
  it.each([
    ["bg-app", ".bg-app", "background-color: var(--nx-app);"],
    ["text-fg", ".text-fg", "color: var(--nx-fg);"],
    ["rounded-md", ".rounded-md", "border-radius: var(--nx-radius-md);"],
    ["p-4", ".p-4", "padding: calc(var(--nx-space-1) * 4);"],
    ["p-role-inset-card", ".p-role-inset-card", "padding: var(--nx-space-role-inset-card);"],
    ["border-line", ".border-line", "border-color: var(--nx-line);"],
    ["bg-primary-600", ".bg-primary-600", "background-color: var(--nx-color-primary-600);"],
    ["bg-aurora", ".bg-aurora", "background-image: var(--nx-color-brand-aurora);"],
    ["font-heading", ".font-heading", "font-family: var(--nx-font-family-heading);"],
    ["text-md", ".text-md", "font-size: var(--nx-font-size-md);"],
    ["max-w-chat", ".max-w-chat", "max-width: var(--nx-layout-chat);"],
    ["max-w-prose", ".max-w-prose", "max-width: var(--nx-layout-prose);"],
    ["z-modal", ".z-modal", "z-index: var(--nx-z-modal);"],
    ["opacity-disabled", ".opacity-disabled", "opacity: var(--nx-opacity-disabled);"],
    ["rounded-pill", ".rounded-pill", "border-radius: var(--nx-radius-pill);"],
  ])("%s czyta wartość z tokenu", async (className, selector, declaration) => {
    const css = await compileClasses([className]);
    expect(ruleBody(css, selector)).toBe(declaration);
  });

  it("używa cienia z tokenu elevation", async () => {
    const css = await compileClasses(["shadow-raised"]);
    expect(ruleBody(css, ".shadow-raised")).toContain("--tw-shadow: var(--nx-elevation-raised);");
  });

  it("zamienia styl tekstu na skrót font i odstęp liter", async () => {
    const css = await compileClasses(["text-style-h1"]);
    expect(ruleBody(css, ".text-style-h1")).toBe(
      "font: var(--nx-text-style-h1); letter-spacing: var(--nx-text-style-h1-tracking);",
    );
  });

  it("ustawia domyślny czas i krzywą przejścia z tokenów ruchu", async () => {
    const css = await compileClasses(["transition-colors"]);
    expect(ruleBody(css, ".transition-colors")).toContain(
      "var(--tw-duration, var(--nx-duration-base))",
    );
    expect(ruleBody(css, ".transition-colors")).toContain(
      "var(--tw-ease, var(--nx-easing-standard))",
    );
  });

  it("usuwa domyślną paletę Tailwinda", async () => {
    const css = await compileClasses(["bg-blue-500", "bg-red-500", "rounded-3xl"]);
    expect(css).not.toContain(".bg-blue-500");
    expect(css).not.toContain(".bg-red-500");
    expect(css).not.toContain(".rounded-3xl");
  });
});

describe("wariant dark", () => {
  it("działa dla data-theme dark i amoled oraz dla preferencji systemu bez data-theme", async () => {
    const css = (await compileClasses(["dark:bg-app"])).replace(/\s+\)/g, ")");
    expect(css).toContain(
      '.dark\\:bg-app:where([data-theme="dark"], [data-theme="dark"] *, [data-theme="amoled"], [data-theme="amoled"] *)',
    );
    expect(css).toContain("@media (prefers-color-scheme: dark)");
    expect(css).toContain(
      ".dark\\:bg-app:where(:root:not([data-theme]), :root:not([data-theme]) *)",
    );
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
