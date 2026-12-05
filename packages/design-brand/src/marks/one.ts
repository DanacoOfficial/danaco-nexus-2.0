// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/one.ts
// Responsibility:   Implements one.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, polar } from "../geometry/path.js";
import { DOT_RADIUS, STROKE_WIDTH } from "../geometry/tile.js";
import { LAGUNA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

const CENTER = 42;
const AXIS_RADIUS = 19;
const GAP_ANGLE = -45;
const CLEARANCE = 3.5;

/** Połowa kąta przerwy: zakończenie kreski (r 6), odstęp i punkt (r 6,5) mieszczą się na osi okręgu. */
const gapHalfAngle =
  (2 * Math.asin((STROKE_WIDTH / 2 + CLEARANCE + DOT_RADIUS) / (2 * AXIS_RADIUS)) * 180) / Math.PI;

const satellite = polar(CENTER, CENTER, AXIS_RADIUS, GAP_ANGLE);

export const one: Mark = {
  id: "one",
  productName: "Nexus One",
  wordmark: nexusWord("one"),
  tile: LAGUNA,
  glyphPaint: "white",
  glyphShadow: true,
  glyph: strokeGlyph(
    [
      {
        segments: [
          arc(
            CENTER,
            CENTER,
            AXIS_RADIUS,
            GAP_ANGLE + gapHalfAngle,
            GAP_ANGLE + 360 - gapHalfAngle,
          ),
        ],
      },
    ],
    [{ cx: satellite.x, cy: satellite.y, r: DOT_RADIUS }],
  ),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
