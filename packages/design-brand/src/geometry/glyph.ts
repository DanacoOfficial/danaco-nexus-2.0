// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/geometry/glyph.ts
// Responsibility:   Implements glyph.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { arc, circle, line, move, pathData, polar, segmentBounds } from "./path.js";
import type { Bounds, Segment } from "./path.js";
import {
  ARCH_AXIS_RADIUS,
  ARCH_CENTER_X,
  ARCH_CENTER_Y,
  DOT_RADIUS,
  STROKE_WIDTH,
} from "./tile.js";

export interface StrokeShape {
  readonly segments: readonly Segment[];
  readonly closed?: boolean;
  readonly filled?: boolean;
  readonly opacity?: number;
}

export interface Dot {
  readonly cx: number;
  readonly cy: number;
  readonly r: number;
  readonly opacity?: number;
}

export interface Outline {
  readonly d: string;
  readonly bounds: Bounds;
}

/**
 * Glif zbudowany z kresek o stałej grubości i półkolistych zakończeniach, punktów oraz
 * (wyłącznie dla znaków istniejących, których geometria jest zatwierdzona) gotowych konturów.
 */
export interface Glyph {
  readonly strokes: readonly StrokeShape[];
  readonly dots: readonly Dot[];
  readonly outlines: readonly Outline[];
  readonly strokeWidth: number;
}

export function strokeGlyph(strokes: readonly StrokeShape[], dots: readonly Dot[] = []): Glyph {
  return { strokes, dots, outlines: [], strokeWidth: STROKE_WIDTH };
}

export function strokeBounds(shape: StrokeShape, strokeWidth: number): Bounds {
  const bounds = segmentBounds(shape.segments);
  const half = strokeWidth / 2;
  return {
    minX: bounds.minX - half,
    minY: bounds.minY - half,
    maxX: bounds.maxX + half,
    maxY: bounds.maxY + half,
  };
}

export function glyphBounds(glyph: Glyph): Bounds {
  const parts: Bounds[] = [
    ...glyph.strokes.map((shape) => strokeBounds(shape, glyph.strokeWidth)),
    ...glyph.dots.map((dot) => ({
      minX: dot.cx - dot.r,
      minY: dot.cy - dot.r,
      maxX: dot.cx + dot.r,
      maxY: dot.cy + dot.r,
    })),
    ...glyph.outlines.map((outline) => outline.bounds),
  ];
  return {
    minX: Math.min(...parts.map((part) => part.minX)),
    minY: Math.min(...parts.map((part) => part.minY)),
    maxX: Math.max(...parts.map((part) => part.maxX)),
    maxY: Math.max(...parts.map((part) => part.maxY)),
  };
}

export function strokePathData(shape: StrokeShape): string {
  return pathData(shape.segments, shape.closed ?? false);
}

export const centerDot = (cy = ARCH_CENTER_Y): Dot => ({
  cx: ARCH_CENTER_X,
  cy,
  r: DOT_RADIUS,
});

/** Funkcja zwraca łuk „n”: oś R 19 wokół (42; 41), nogi w dół do `legEnd`; krawędzie mają R 25 i R 13. */
export function archSegments(legEnd = 63): Segment[] {
  const left = ARCH_CENTER_X - ARCH_AXIS_RADIUS;
  const right = ARCH_CENTER_X + ARCH_AXIS_RADIUS;
  return [
    move(left, legEnd),
    line(left, ARCH_CENTER_Y),
    arc(ARCH_CENTER_X, ARCH_CENTER_Y, ARCH_AXIS_RADIUS, 180, 360),
    line(right, legEnd),
  ];
}

export { circle, polar };

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
