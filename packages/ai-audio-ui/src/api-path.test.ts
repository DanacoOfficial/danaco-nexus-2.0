// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-audio-ui/src/api-path.test.ts
// Responsibility:   Implements api-path.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { AUDIO_API_PREFIX, audioApiPath } from "./index";

describe("audioApiPath", () => {
  it("dopisuje prefiks API modułu", () => {
    expect(audioApiPath("/projects")).toBe(`${AUDIO_API_PREFIX}/projects`);
  });

  it("odrzuca ścieżkę bez ukośnika", () => {
    expect(() => audioApiPath("projects")).toThrow("ukośnika");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
