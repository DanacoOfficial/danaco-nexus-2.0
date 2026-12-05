// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/path.test.ts
// Responsibility:   Implements path.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { arc, circle, line, move, pathData, polar, segmentBounds } from "../src/geometry/path.js";

describe("ścieżki", () => {
  it("zapisuje łuki z flagami dużego łuku i kierunku", () => {
    expect(pathData([move(23, 41), arc(42, 41, 19, 180, 360)])).toBe("M23 41A19 19 0 0 1 61 41");
    expect(pathData([arc(42, 41, 19, 0, 270)])).toBe("M61 41A19 19 0 1 1 42 22");
    expect(pathData([arc(42, 41, 19, 360, 180)])).toBe("M61 41A19 19 0 0 0 23 41");
  });

  it("dołącza odcinek do początku łuku, gdy pióro jest gdzie indziej", () => {
    expect(pathData([move(0, 0), arc(10, 10, 5, 0, 90)], true)).toBe("M0 0L15 10A5 5 0 0 1 10 15Z");
    expect(pathData([move(15, 10), arc(10, 10, 5, 0, 90), line(1, 2)])).toBe(
      "M15 10A5 5 0 0 1 10 15L1 2",
    );
  });

  it("liczy obrys łuków i okręgów", () => {
    const bounds = segmentBounds(circle(10, 20, 5));
    expect(bounds).toEqual({ minX: 5, minY: 15, maxX: 15, maxY: 25 });
    expect(() => segmentBounds([])).toThrow("Pusta ścieżka");
    expect(polar(0, 0, 10, 90)).toEqual({ x: 0, y: 10 });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
