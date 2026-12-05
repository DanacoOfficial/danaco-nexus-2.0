// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/time.test.ts
// Responsibility:   Implements time.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { ffmpegTime, formatTime, parseTime } from "./time.js";

describe("formatTime", () => {
  it.each([
    [0, "0:00"],
    [75.4, "1:15.4"],
    [3725, "1:02:05"],
    [59.96, "1:00"],
    [9, "0:09"],
    [600, "10:00"],
    [3600.5, "1:00:00.5"],
  ])("formatuje %s s jako %s", (seconds, expected) => {
    expect(formatTime(seconds)).toBe(expected);
  });

  it.each([-1, Number.NaN, Number.POSITIVE_INFINITY])("zwraca 0:00 dla %s", (seconds) => {
    expect(formatTime(seconds)).toBe("0:00");
  });
});

describe("parseTime", () => {
  it.each([
    ["1:15.4", 75.4],
    ["1:02:05", 3725],
    ["90", 90],
    ["0:30", 30],
    ["  2:00 ", 120],
    ["1:15,5", 75.5],
  ])("odczytuje %s", (text, expected) => {
    expect(parseTime(text)).toBeCloseTo(expected);
  });

  it.each(["1:75", "abc", "", "1:2:3:4", "-5", "1::2", "1:60"])("odrzuca %s", (text) => {
    expect(parseTime(text)).toBeNull();
  });

  it("odczytuje to, co zapisał formatTime", () => {
    expect(parseTime(formatTime(3725))).toBe(3725);
  });
});

describe("ffmpegTime", () => {
  it.each([
    [75.4, "00:01:15.4"],
    [3725, "01:02:05"],
    [0, "00:00:00"],
    [0.25, "00:00:00.3"],
  ])("zapisuje %s s jako %s", (seconds, expected) => {
    expect(ffmpegTime(seconds)).toBe(expected);
  });

  it("zapis zero sekund spełnia wzorzec czasu FFmpeg", () => {
    expect(ffmpegTime(0)).toMatch(/^\d{1,2}(:\d{2}){0,2}(\.\d+)?$/);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
