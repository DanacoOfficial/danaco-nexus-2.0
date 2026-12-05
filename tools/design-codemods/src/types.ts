// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Wynik przekształcenia jednego pliku. */
export interface TransformResult {
  readonly output: string;
  /** Pole zawiera liczbę zamienionych wystąpień. */
  readonly changes: number;
  /** Miejsca, których przekształcenie nie obejmuje i które wymagają ręcznej zmiany. */
  readonly warnings: readonly string[];
}

export interface TransformContext {
  /** Zmienia także deklaracje starych zmiennych, nie tylko odwołania `var(--…)`. */
  readonly declarations: boolean;
  /** Pole zawiera rozszerzenie przekształcanego pliku z kropką, małymi literami, na przykład `.css`. */
  readonly extension: string;
}

export type Transform = (source: string, context: TransformContext) => TransformResult;

export function unchanged(source: string, warnings: readonly string[] = []): TransformResult {
  return { output: source, changes: 0, warnings };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
