// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type Distribution = "npm" | "release";

export interface Asset {
  /** Pole zawiera ścieżkę względem katalogu wyjściowego, z ukośnikami. */
  readonly path: string;
  readonly content: Buffer | string;
  /** `npm` — wchodzi do paczki; `release` — tylko do katalogu wersji rejestru (rastry). */
  readonly distribution: Distribution;
}

export const vector = (path: string, content: string): Asset => ({
  path,
  content,
  distribution: "npm",
});

export const release = (path: string, content: Buffer | string): Asset => ({
  path,
  content,
  distribution: "release",
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
