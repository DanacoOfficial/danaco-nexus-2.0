// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/css.test.ts
// Responsibility:   Implements css.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { formatThemeCss, formatTokensCss } from "../src/generator/css.ts";
import { formatResolvedJson } from "../src/generator/json.ts";
import { THEMES } from "../src/index.ts";
import { tokenSet } from "./support/token-set.ts";

describe("css", () => {
  it("zawiera motyw jasny w :root, ciemny przy preferencji systemu i bloki [data-theme]", async () => {
    const css = formatTokensCss(await tokenSet());
    expect(css).toContain(":root {\n  color-scheme: light;");
    expect(css).toContain("@media (prefers-color-scheme: dark) {\n  :root:not([data-theme]) {");
    for (const theme of THEMES) expect(css).toContain(`[data-theme="${theme}"] {`);
    expect(css).toContain("--nx-app: var(--nx-color-neutral-50);");
    expect(css).toContain("--nx-text-style-body-tracking: var(--nx-font-letter-spacing-normal);");
  });

  it("zeruje czasy ruchu przy prefers-reduced-motion i data-reduced-motion", async () => {
    const css = formatTokensCss(await tokenSet());
    const media = css.slice(css.indexOf("@media (prefers-reduced-motion: reduce)"));
    expect(media).toContain("--nx-duration-base: 0ms;");
    expect(media).toContain("--nx-stagger-step: 0ms;");
    expect(media).toContain(':root[data-reduced-motion="true"] {');
    expect(media).not.toContain("--nx-delay-");
  });

  it("zapisuje osobny arkusz każdego motywu z właściwym color-scheme", async () => {
    const set = await tokenSet();
    expect(formatThemeCss("amoled", set)).toContain("color-scheme: dark;");
    expect(formatThemeCss("light", set)).toContain("color-scheme: light;");
  });
});

describe("json rozwiązany", () => {
  it("zawiera wartości bez odwołań kluczowane nazwami zmiennych", async () => {
    const json = JSON.parse(formatResolvedJson(await tokenSet())) as {
      core: Record<string, string>;
      themes: Record<string, Record<string, string>>;
    };
    expect(json.core["--nx-radius-md"]).toBe("10px");
    expect(json.themes["light"]?.["--nx-accent"]).toBe("#5F3ACD");
    expect(json.themes["dark"]?.["--nx-accent"]).toBe("#A298FE");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
