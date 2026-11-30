// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
export const AUDIO_API_PREFIX = "/api/audio/v1";

/** Ścieżka trasy API modułu audio; `path` zaczyna się od ukośnika. */
export function audioApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka trasy musi zaczynać się od ukośnika: ${path}`);
  }
  return `${AUDIO_API_PREFIX}${path}`;
}
