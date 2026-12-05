// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/support/color-difference.ts
// Responsibility:   Implements color-difference.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { parseHexColor } from "../../src/contrast.ts";

const WHITE_POINT = { x: 0.95047, y: 1, z: 1.08883 };

function linear(channel: number): number {
  const value = channel / 255;
  return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
}

function labComponent(ratio: number): number {
  return ratio > 0.008856 ? Math.cbrt(ratio) : 7.787 * ratio + 16 / 116;
}

function toLab(hex: string): [number, number, number] {
  const { r, g, b } = parseHexColor(hex);
  const [lr, lg, lb] = [linear(r), linear(g), linear(b)] as const;
  const x = labComponent((0.4124 * lr + 0.3576 * lg + 0.1805 * lb) / WHITE_POINT.x);
  const y = labComponent((0.2126 * lr + 0.7152 * lg + 0.0722 * lb) / WHITE_POINT.y);
  const z = labComponent((0.0193 * lr + 0.1192 * lg + 0.9505 * lb) / WHITE_POINT.z);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}

/** Funkcja zwraca różnicę barw ΔE (CIE76) między dwoma kolorami szesnastkowymi. */
export function colorDifference(first: string, second: string): number {
  const [l1, a1, b1] = toLab(first);
  const [l2, a2, b2] = toLab(second);
  return Math.hypot(l1 - l2, a1 - a2, b1 - b2);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
