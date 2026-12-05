// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
export const VIDEO_API_PREFIX = "/api/video/v1";

/** Ścieżka trasy API modułu video; `path` zaczyna się od ukośnika. */
export function videoApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka trasy musi zaczynać się od ukośnika: ${path}`);
  }
  return `${VIDEO_API_PREFIX}${path}`;
}
