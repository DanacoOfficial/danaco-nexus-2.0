// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/geometry/tile.ts
// Responsibility:   Implements tile.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { n } from "../number-text.js";

export const GRID_SIZE = 84;
export const TILE_EXPONENT = 4.6;
export const STROKE_WIDTH = 12;
export const DOT_RADIUS = 6.5;
export const ARCH_AXIS_RADIUS = 19;
export const ARCH_CENTER_X = 42;
export const ARCH_CENTER_Y = 41;

const TILE_SAMPLES = 192;

export function round(value: number): number {
  return Math.round(value * 100) / 100;
}

export function superellipsePoint(
  angle: number,
  size: number,
  exponent: number,
): { x: number; y: number } {
  const half = size / 2;
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  return {
    x: half + half * Math.sign(cos) * Math.abs(cos) ** (2 / exponent),
    y: half + half * Math.sign(sin) * Math.abs(sin) ** (2 / exponent),
  };
}

export function superellipsePath(size = GRID_SIZE, exponent = TILE_EXPONENT): string {
  const points: string[] = [];
  for (let step = 0; step < TILE_SAMPLES; step += 1) {
    const { x, y } = superellipsePoint((2 * Math.PI * step) / TILE_SAMPLES, size, exponent);
    points.push(`${n(round(x))} ${n(round(y))}`);
  }
  return `M${points.join("L")}Z`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
