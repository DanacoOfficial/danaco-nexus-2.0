// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/render/glyph.ts
// Responsibility:   Implements glyph.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { n } from "../number-text.js";
import { strokePathData } from "../geometry/glyph.js";
import type { Glyph } from "../geometry/glyph.js";

const opacityAttribute = (opacity: number | undefined): string =>
  opacity === undefined ? "" : ` opacity="${n(opacity)}"`;

/** Funkcja zwraca kreski, punkty i kontury glifu jednym kolorem (`paint`: kolor, `url(#…)` albo `currentColor`). */
export function glyphMarkup(glyph: Glyph, paint: string): string {
  const strokes = glyph.strokes
    .map((shape) => {
      const fill = shape.filled === true ? paint : "none";
      return `<path fill="${fill}" d="${strokePathData(shape)}"${opacityAttribute(shape.opacity)}/>`;
    })
    .join("");
  const wrapped =
    strokes === ""
      ? ""
      : `<g stroke="${paint}" stroke-width="${n(glyph.strokeWidth)}" stroke-linecap="round" stroke-linejoin="round">${strokes}</g>`;
  const dots = glyph.dots
    .map(
      (dot) =>
        `<circle cx="${n(dot.cx)}" cy="${n(dot.cy)}" r="${n(dot.r)}" fill="${paint}"${opacityAttribute(dot.opacity)}/>`,
    )
    .join("");
  const outlines = glyph.outlines.map((outline) => `<path fill="${paint}" d="${outline.d}"/>`);
  return `${wrapped}${dots}${outlines.join("")}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
