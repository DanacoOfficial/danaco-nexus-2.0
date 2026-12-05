// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-styles/tests/css-rules.test.ts
// Responsibility:   Implements css-rules.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { definedTokenNames } from "./support/tokens.ts";

const SOURCE_DIR = join(import.meta.dirname, "..", "src");
const files = readdirSync(SOURCE_DIR).filter((file) => file.endsWith(".css"));
const sources = new Map(files.map((file) => [file, readFileSync(join(SOURCE_DIR, file), "utf8")]));
const withoutComments = (css: string) => css.replace(/\/\*[\s\S]*?\*\//g, "");

describe("reguły CSS komponentów", () => {
  it("nie zawiera kolorów zapisanych wprost ani funkcji kolorów z liczbami", () => {
    for (const [file, css] of sources) {
      const code = withoutComments(css);
      expect(code.match(/#[0-9a-fA-F]{3,8}\b/g), `${file}: kolor szesnastkowy`).toBeNull();
      expect(
        code.match(/\b(?:rgba?|hsla?|oklch|oklab|lab|lch|hwb)\(/g),
        `${file}: funkcja koloru`,
      ).toBeNull();
    }
  });

  it("używa tylko zmiennych zdefiniowanych w tokenach, w arkuszu albo z wartością zastępczą", async () => {
    const defined = await definedTokenNames();
    const declaredLocally = new Set<string>();
    for (const css of sources.values()) {
      for (const match of withoutComments(css).matchAll(/(--nx-[\w-]+)\s*:/g)) {
        declaredLocally.add(match[1] ?? "");
      }
    }
    const unknown: string[] = [];
    for (const [file, css] of sources) {
      for (const match of withoutComments(css).matchAll(/var\((--nx-[\w-]+)\s*([,)])/g)) {
        const name = match[1] ?? "";
        const hasFallback = match[2] === ",";
        if (!hasFallback && !defined.has(name) && !declaredLocally.has(name)) {
          unknown.push(`${file}: ${name}`);
        }
      }
    }
    expect(unknown).toEqual([]);
  });

  it("odwołuje się wyłącznie do zdefiniowanych animacji", () => {
    const all = [...sources.values()].map(withoutComments).join("\n");
    const defined = new Set([...all.matchAll(/@keyframes\s+([\w-]+)/g)].map((match) => match[1]));
    const used = [...all.matchAll(/animation(?:-name)?\s*:\s*([\w-]+)/g)].map((match) => match[1]);
    expect(used.length).toBeGreaterThan(0);
    for (const name of used) expect(defined, `animacja ${name ?? ""}`).toContain(name);
  });

  it("animuje w klatkach kluczowych wyłącznie właściwości kompozytora", () => {
    const allowed = new Set(["transform", "translate", "scale", "rotate", "opacity"]);
    const all = [...sources.values()].map(withoutComments).join("\n");
    for (const block of all.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}/g)) {
      for (const declaration of (block[2] ?? "").matchAll(/([\w-]+)\s*:/g)) {
        expect(allowed, `${block[1] ?? ""}: ${declaration[1] ?? ""}`).toContain(declaration[1]);
      }
    }
  });

  it("żaden plik nie przekracza 400 linii", () => {
    for (const [file, css] of sources) {
      expect(css.split("\n").length, file).toBeLessThanOrEqual(400);
    }
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
