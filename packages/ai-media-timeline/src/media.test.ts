// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/media.test.ts
// Responsibility:   Implements media.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { isVideo } from "./media.js";

describe("isVideo", () => {
  it.each([
    ["video/mp4", "a.bin"],
    ["application/octet-stream", "film.MOV"],
    ["", "klip.webm"],
    ["", "nagranie.mkv"],
  ])("rozpoznaje wideo (%s, %s)", (mime, name) => {
    expect(isVideo(mime, name)).toBe(true);
  });

  it.each([
    ["audio/mpeg", "a.mp3"],
    ["image/png", "zdjecie.png"],
    ["", "mp4"],
    ["", "film.mp4.txt"],
  ])("odrzuca niewideo (%s, %s)", (mime, name) => {
    expect(isVideo(mime, name)).toBe(false);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
