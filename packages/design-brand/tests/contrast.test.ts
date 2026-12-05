// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/contrast.test.ts
// Responsibility:   Implements contrast.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { blend, contrastRatio, parseHex, relativeLuminance } from "../src/contrast.js";
import { MARKS } from "../src/marks/index.js";
import { SHADOW_OPACITY } from "../src/render/symbol.js";

const MIN_CONTRAST = 3;
const WHITE = parseHex("#FFFFFF");
const BLACK = parseHex("#000000");

function glyphColors(paint: (typeof MARKS)[number]["glyphPaint"]): string[] {
  return paint === "white" ? ["#FFFFFF"] : paint.stops.map(([, color]) => color);
}

describe("kontrast glifu (WCAG 1.4.11, 3:1) na każdym przystanku gradientu kafla", () => {
  it.each(MARKS.map((mark) => [mark.id, mark] as const))("%s", (_id, mark) => {
    const plain = mark.tile.stops.flatMap(([, tile]) =>
      glyphColors(mark.glyphPaint).map((glyph) => contrastRatio(parseHex(glyph), parseHex(tile))),
    );
    const needsShadow = Math.min(...plain) < MIN_CONTRAST;
    expect(mark.glyphShadow).toBe(needsShadow);

    if (needsShadow) {
      for (const [, tile] of mark.tile.stops) {
        const shaded = blend(parseHex(tile), BLACK, SHADOW_OPACITY);
        expect(contrastRatio(WHITE, shaded)).toBeGreaterThanOrEqual(MIN_CONTRAST);
      }
    }
  });
});

describe("kontrast", () => {
  it("zwraca 21:1 dla bieli na czerni i 1:1 dla tego samego koloru", () => {
    expect(contrastRatio(WHITE, BLACK)).toBeCloseTo(21, 5);
    expect(contrastRatio(WHITE, WHITE)).toBe(1);
    expect(relativeLuminance(BLACK)).toBe(0);
  });

  it("odrzuca zapis koloru inny niż #RRGGBB", () => {
    expect(() => parseHex("#FFF")).toThrow("Nieprawidłowy kolor");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
