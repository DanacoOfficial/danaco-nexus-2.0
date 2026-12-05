// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/mail.ts
// Responsibility:   Implements mail.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Glyph } from "../geometry/glyph.js";
import { AURORA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

/** Znak ma dwa łuki „m” z ADR-0013 Nexus Mail: kontur jest zatwierdzony, kreska ma 10 jednostek (nie 12), bez punktu. */
const LEGACY_STROKE_WIDTH = 10;

const glyph: Glyph = {
  strokes: [],
  dots: [],
  outlines: [
    {
      d: "M13 63V40A14.5 14.5 0 0 1 42 40A14.5 14.5 0 0 1 71 40V63A5 5 0 0 1 61 63V40A4.5 4.5 0 0 0 52 40V63A5 5 0 0 1 42 63A5 5 0 0 1 32 63V40A4.5 4.5 0 0 0 23 40V63A5 5 0 0 1 13 63Z",
      bounds: { minX: 13, minY: 25.5, maxX: 71, maxY: 68 },
    },
  ],
  strokeWidth: LEGACY_STROKE_WIDTH,
};

export const mail: Mark = {
  id: "mail",
  productName: "Nexus Mail",
  wordmark: nexusWord("mail"),
  tile: AURORA,
  glyphPaint: "white",
  glyphShadow: true,
  glyph,
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
