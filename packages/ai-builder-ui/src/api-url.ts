// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-builder-ui/src/api-url.ts
// Responsibility:   Implements api-url.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const BUILDER_API_PREFIX = "/api/builder/v1";

/** Adres trasy API modułu; ścieżka musi zaczynać się od `/` i nie może wychodzić poza prefiks. */
export function builderApiUrl(path: string): string {
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new Error(`Ścieżka API musi zaczynać się od pojedynczego znaku /: ${path}`);
  }
  if (path.split("/").includes("..")) {
    throw new Error(`Ścieżka API nie może zawierać segmentu "..": ${path}`);
  }
  return `${BUILDER_API_PREFIX}${path}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
