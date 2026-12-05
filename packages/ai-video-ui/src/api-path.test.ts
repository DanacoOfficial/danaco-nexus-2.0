// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-video-ui/src/api-path.test.ts
// Responsibility:   Implements api-path.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { VIDEO_API_PREFIX, videoApiPath } from "./index";

describe("videoApiPath", () => {
  it("dopisuje prefiks API modułu", () => {
    expect(videoApiPath("/projects")).toBe(`${VIDEO_API_PREFIX}/projects`);
  });

  it("odrzuca ścieżkę bez ukośnika", () => {
    expect(() => videoApiPath("projects")).toThrow("ukośnika");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
