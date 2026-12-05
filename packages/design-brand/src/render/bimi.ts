// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/render/bimi.ts
// Responsibility:   Implements bimi.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { n } from "../number-text.js";
import { GRID_SIZE, superellipsePath } from "../geometry/tile.js";
import type { Mark } from "../marks/types.js";

const MARGIN_RATIO = 0.1;
const GLYPH_COLOR = "#FFFFFF";

/**
 * Logo BIMI w profilu SVG Tiny PS: pełne tło, bez filtrów, masek, napisów i stylów; wyłącznie
 * znaki z gotowym konturem glifu (Mail), bo kreski o zaokrąglonych zakończeniach nie są częścią profilu.
 */
export function bimiSvg(mark: Mark): string {
  if (mark.glyph.strokes.length > 0 || mark.glyph.dots.length > 0) {
    throw new Error(`Znak ${mark.id} nie ma glifu w postaci konturu i nie nadaje się do BIMI`);
  }
  const offset = n(GRID_SIZE * MARGIN_RATIO);
  const scale = n(1 - 2 * MARGIN_RATIO);
  const size = n(GRID_SIZE);
  const stops = mark.tile.stops
    .map(([position, color]) => `<stop offset="${n(position)}" stop-color="${color}"/>`)
    .join("");
  const outlines = mark.glyph.outlines
    .map((outline) => `<path fill="${GLYPH_COLOR}" d="${outline.d}"/>`)
    .join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" version="1.2" baseProfile="tiny-ps" viewBox="0 0 ${size} ${size}"><title>${mark.productName}</title><defs><linearGradient id="tile" x1="0" y1="0" x2="1" y2="1">${stops}</linearGradient></defs><rect width="${size}" height="${size}" fill="${GLYPH_COLOR}"/><g transform="translate(${offset} ${offset}) scale(${scale})"><path fill="url(#tile)" d="${superellipsePath()}"/>${outlines}</g></svg>\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
