// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/tile.test.ts
// Responsibility:   Implements tile.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import {
  GRID_SIZE,
  TILE_EXPONENT,
  superellipsePath,
  superellipsePoint,
} from "../src/geometry/tile.js";

describe("kafel", () => {
  it("leży na superelipsie o wykładniku 4,6", () => {
    for (let step = 0; step < 64; step += 1) {
      const { x, y } = superellipsePoint((2 * Math.PI * step) / 64, GRID_SIZE, TILE_EXPONENT);
      const half = GRID_SIZE / 2;
      const sum =
        Math.abs((x - half) / half) ** TILE_EXPONENT + Math.abs((y - half) / half) ** TILE_EXPONENT;
      expect(sum).toBeCloseTo(1, 6);
    }
  });

  it("jest zapisany w siatce 84 j. bez wyjścia poza pole", () => {
    const numbers =
      superellipsePath()
        .match(/-?\d+(\.\d+)?/g)
        ?.map(Number) ?? [];
    expect(numbers.length).toBe(192 * 2);
    expect(Math.min(...numbers)).toBeGreaterThanOrEqual(0);
    expect(Math.max(...numbers)).toBeLessThanOrEqual(GRID_SIZE);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
