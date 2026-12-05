// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-workspace-ui/src/api-paths.ts
// Responsibility:   Implements api-paths.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const WORKSPACE_API_PREFIX = "/api/workspace/v1";

export function workspaceApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka API musi zaczynać się od ukośnika: ${path}`);
  }
  return `${WORKSPACE_API_PREFIX}${path}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
