// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/compat.test.ts
// Responsibility:   Implements compat.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { formatCompatCss, loadCompatLayers } from "../src/generator/compat.ts";
import { COMPAT_DIR, tokenSet, valuesByVariable } from "./support/token-set.ts";
import { compatLayer, declaredVariables, readFixture } from "./support/compat.ts";

const LEGACY_SHEETS = {
  "nexus-ai": "nexus-ai-tokens.css",
  "nexus-mail": "nexus-mail-tokens.css",
} as const;

describe.each(Object.entries(LEGACY_SHEETS))("warstwa zgodności %s", (name, fixture) => {
  it("ma alias dla każdej zmiennej ze starego arkusza tokenów (0 brakujących)", async () => {
    const { aliases } = await compatLayer(name);
    const missing = declaredVariables(readFixture(fixture)).filter(
      (legacy) => !(legacy in aliases),
    );
    expect(missing).toEqual([]);
  });

  it("nie zawiera aliasów dla nazw spoza starego arkusza", async () => {
    const { aliases } = await compatLayer(name);
    const legacy = new Set(declaredVariables(readFixture(fixture)));
    expect(Object.keys(aliases).filter((alias) => !legacy.has(alias))).toEqual([]);
  });

  it("wskazuje wyłącznie istniejące zmienne --nx-*", async () => {
    const { aliases } = await compatLayer(name);
    const set = await tokenSet();
    const known = valuesByVariable([...set.core, ...set.themes.light]);
    const unknown = Object.values(aliases).filter((target) => !known.has(target));
    expect(unknown).toEqual([]);
  });

  it("generuje arkusz z deklaracją var() dla każdego aliasu", async () => {
    const layer = await compatLayer(name);
    const css = formatCompatCss(layer, await tokenSet());
    for (const [legacy, current] of Object.entries(layer.aliases)) {
      expect(css).toContain(`  ${legacy}: var(${current});`);
    }
  });
});

describe("selektory motywu ciemnego starych aplikacji", () => {
  it("nexus-ai: .dark dostaje role motywu ciemnego i aliasy", async () => {
    const css = formatCompatCss(await compatLayer("nexus-ai"), await tokenSet());
    expect(css).toContain(":root,\n[data-theme],\n.dark {");
    expect(css).toContain(".dark {\n  color-scheme: dark;");
    expect(css).toContain("--nx-app: var(--nx-color-neutral-950);");
  });

  it("nexus-mail: wygaszony motyw midnight używa ról motywu ciemnego", async () => {
    const css = formatCompatCss(await compatLayer("nexus-mail"), await tokenSet());
    expect(css).toContain('[data-theme="midnight"] {\n  color-scheme: dark;');
  });
});

describe("wczytanie map zgodności", () => {
  it("wczytuje obie warstwy z katalogu compat", async () => {
    const layers = await loadCompatLayers(COMPAT_DIR);
    expect(layers.map((layer) => layer.name)).toEqual(["nexus-ai", "nexus-mail"]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
