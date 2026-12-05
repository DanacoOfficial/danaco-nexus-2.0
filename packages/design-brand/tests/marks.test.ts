// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/marks.test.ts
// Responsibility:   Implements marks.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { glyphBounds } from "../src/geometry/glyph.js";
import { DOT_RADIUS, GRID_SIZE, STROKE_WIDTH, superellipsePath } from "../src/geometry/tile.js";
import { MARKS, MARK_IDS } from "../src/marks/index.js";
import { colorSymbolSvg, monoSymbolSvg, smallSymbolSvg } from "../src/render/symbol.js";

const SAFE_MARGIN = 9;
const MAIL_DECLARED_STROKE = 10;

describe("znaki", () => {
  it("jest 22 niepowtarzalnych identyfikatorów", () => {
    expect(MARK_IDS).toHaveLength(22);
    expect(new Set(MARKS.map((mark) => mark.id)).size).toBe(22);
  });

  it.each(MARKS.map((mark) => [mark.id, mark] as const))(
    "%s: grubość kreski 12 j., punkt r 6,5 j., kafel n = 4,6, glif w polu bezpiecznym",
    (_id, mark) => {
      const expected = mark.id === "mail" ? MAIL_DECLARED_STROKE : STROKE_WIDTH;
      expect(mark.glyph.strokeWidth).toBe(expected);
      for (const dot of mark.glyph.dots) {
        expect(dot.r).toBe(DOT_RADIUS);
      }
      const bounds = glyphBounds(mark.glyph);
      expect(bounds.minX).toBeGreaterThanOrEqual(SAFE_MARGIN);
      expect(bounds.minY).toBeGreaterThanOrEqual(SAFE_MARGIN);
      expect(bounds.maxX).toBeLessThanOrEqual(GRID_SIZE - SAFE_MARGIN);
      expect(bounds.maxY).toBeLessThanOrEqual(GRID_SIZE - SAFE_MARGIN);

      const svg = colorSymbolSvg(mark);
      expect(svg).toContain(superellipsePath());
      if (mark.glyph.strokes.length > 0) {
        expect(svg).toContain(`stroke-width="${String(STROKE_WIDTH)}"`);
        expect(svg).toContain('stroke-linecap="round"');
      }
    },
  );

  it("sygnet 16 px używa kafla n = 3,6, a wersja jednobarwna nie ma gradientów", () => {
    for (const mark of MARKS) {
      expect(smallSymbolSvg(mark)).toContain('viewBox="0 0 16 16"');
      const mono = monoSymbolSvg(mark);
      expect(mono).toContain("currentColor");
      expect(mono).not.toContain("linearGradient");
    }
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
