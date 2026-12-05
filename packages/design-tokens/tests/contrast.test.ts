// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/contrast.test.ts
// Responsibility:   Implements contrast.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { composite, contrastRatio, parseHexColor, relativeLuminance } from "../src/contrast.ts";
import { buildContrastPairs, NON_TEXT_MIN_RATIO, TEXT_MIN_RATIO } from "../src/contrast-pairs.ts";
import { THEMES } from "../src/index.ts";
import { tokenSet, valuesByVariable } from "./support/token-set.ts";

describe("contrastRatio", () => {
  it("daje 21:1 dla czerni na bieli i 1:1 dla identycznych kolorów", () => {
    expect(contrastRatio("#000000", "#ffffff")).toBeCloseTo(21, 5);
    expect(contrastRatio("#ffffff", "#000000")).toBeCloseTo(21, 5);
    expect(contrastRatio("#777777", "#777777")).toBe(1);
  });

  it("odtwarza wartość referencyjną WebAIM dla #767676 na bieli (4,54:1)", () => {
    expect(contrastRatio("#767676", "#ffffff")).toBeCloseTo(4.54, 2);
  });

  it("nakłada kolor półprzezroczysty na tło przed obliczeniem", () => {
    expect(contrastRatio("#00000080", "#ffffff")).toBe(contrastRatio("#7f7f7f", "#ffffff"));
  });

  it("nakłada półprzezroczyste tło na podłoże", () => {
    expect(contrastRatio("#000000", "#ffffff80", "#ffffff")).toBe(
      contrastRatio("#000000", "#ffffff"),
    );
    expect(contrastRatio("#ffffff", "#00000080", "#ffffff")).toBe(
      contrastRatio("#ffffff", "#7f7f7f"),
    );
  });

  it("obsługuje zapis trzycyfrowy", () => {
    expect(parseHexColor("#fff")).toEqual({ r: 255, g: 255, b: 255, a: 1 });
  });

  it("odrzuca niepoprawny kolor i przezroczyste tło", () => {
    expect(() => parseHexColor("red")).toThrow("Nieprawidłowy kolor");
    expect(() => composite(parseHexColor("#000"), parseHexColor("#ffffff00"))).toThrow(
      "nieprzezroczyste",
    );
  });

  it("liczy luminancję w przestrzeni liniowej poniżej progu 0,04045", () => {
    expect(relativeLuminance(parseHexColor("#0a0a0a"))).toBeCloseTo(0.0030353, 6);
  });
});

describe("pary kontrastu Nexus", () => {
  const pairs = buildContrastPairs();

  it("obejmują tekst (4,5:1) i elementy interfejsu (3:1)", () => {
    expect(pairs.some((pair) => pair.minimum === TEXT_MIN_RATIO)).toBe(true);
    expect(pairs.some((pair) => pair.minimum === NON_TEXT_MIN_RATIO)).toBe(true);
  });

  it.each(THEMES)("motyw %s spełnia WCAG 2.2 AA dla każdej pary", async (theme) => {
    const set = await tokenSet();
    const values = valuesByVariable(set.themes[theme]);
    const lookup = (role: string): string => {
      const value = values.get(`--nx-${role}`);
      if (value === undefined) throw new Error(`Brak roli ${role} w motywie ${theme}`);
      return value;
    };
    const failures = pairs
      .map((pair) => ({
        pair,
        ratio: contrastRatio(
          lookup(pair.foreground),
          lookup(pair.background),
          pair.backdrop === undefined ? undefined : lookup(pair.backdrop),
        ),
      }))
      .filter(({ pair, ratio }) => ratio < pair.minimum)
      .map(
        ({ pair, ratio }) =>
          `${pair.foreground} na ${pair.background}: ${ratio.toFixed(2)} < ${String(pair.minimum)} (${pair.usage})`,
      );
    expect(failures).toEqual([]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
