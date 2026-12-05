// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-workspace-ui/src/api-paths.test.ts
// Responsibility:   Implements api-paths.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { WORKSPACE_API_PREFIX, workspaceApiPath } from "./api-paths";

describe("workspaceApiPath", () => {
  it("dokłada prefiks API modułu workspace", () => {
    expect(workspaceApiPath("/workspaces")).toBe(`${WORKSPACE_API_PREFIX}/workspaces`);
  });

  it("odrzuca ścieżkę bez początkowego ukośnika", () => {
    expect(() => workspaceApiPath("workspaces")).toThrow("ukośnika");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
