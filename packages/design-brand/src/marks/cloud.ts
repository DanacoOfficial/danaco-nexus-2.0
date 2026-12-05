// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/cloud.ts
// Responsibility:   Implements cloud.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move, polar } from "../geometry/path.js";
import type { Point } from "../geometry/path.js";
import { DATA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

const BASE_Y = 60;
const SMALL = { r: 13, cx: 33 } as const;
const LARGE = { r: 19, cx: 45 } as const;

function intersection(
  first: { cx: number; cy: number; r: number },
  second: { cx: number; cy: number; r: number },
): Point {
  const dx = second.cx - first.cx;
  const dy = second.cy - first.cy;
  const distance = Math.hypot(dx, dy);
  const along = (first.r ** 2 - second.r ** 2 + distance ** 2) / (2 * distance);
  const height = Math.sqrt(first.r ** 2 - along ** 2);
  const mx = first.cx + (dx * along) / distance;
  const my = first.cy + (dy * along) / distance;
  const candidates = [
    { x: mx + (dy * height) / distance, y: my - (dx * height) / distance },
    { x: mx - (dy * height) / distance, y: my + (dx * height) / distance },
  ];
  const upper = candidates.reduce((best, next) => (next.y < best.y ? next : best));
  return upper;
}

const angleOf = (cx: number, cy: number, point: Point): number =>
  (Math.atan2(point.y - cy, point.x - cx) * 180) / Math.PI;

const smallCircle = { cx: SMALL.cx, cy: BASE_Y - SMALL.r, r: SMALL.r };
const largeCircle = { cx: LARGE.cx, cy: BASE_Y - LARGE.r, r: LARGE.r };
const joint = intersection(smallCircle, largeCircle);
const smallEnd = ((angleOf(smallCircle.cx, smallCircle.cy, joint) % 360) + 360) % 360;
const largeStart = ((angleOf(largeCircle.cx, largeCircle.cy, joint) % 360) + 360) % 360;
const base = polar(smallCircle.cx, smallCircle.cy, smallCircle.r, 90);

export const cloud: Mark = {
  id: "cloud",
  productName: "Nexus Cloud",
  wordmark: nexusWord("cloud"),
  tile: DATA,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    {
      closed: true,
      segments: [
        move(base.x, base.y),
        arc(smallCircle.cx, smallCircle.cy, smallCircle.r, 90, smallEnd),
        arc(largeCircle.cx, largeCircle.cy, largeCircle.r, largeStart, 450),
        line(base.x, base.y),
      ],
    },
  ]),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
