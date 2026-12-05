// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/generator/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Theme } from "../index.ts";

export const CSS_PREFIX = "nx";

export interface ResolvedToken {
  readonly path: readonly string[];
  /** Pole zawiera typ DTCG tokenu, na przykład `color`, `dimension`, `shadow`. */
  readonly type: string;
  /** Pole zawiera wartość po rozwiązaniu wszystkich odwołań. */
  readonly value: string;
  /** Wartość z odwołaniami zapisanymi jako `var(--nx-…)`; równa `value`, gdy token nie jest odwołaniem. */
  readonly reference: string;
}

export interface TokenSet {
  /** Pole zawiera tokeny niezależne od motywu: skale, typografię, ruch, układ, markę. */
  readonly core: readonly ResolvedToken[];
  /** Pole zawiera role semantyczne każdego motywu. */
  readonly themes: Readonly<Record<Theme, readonly ResolvedToken[]>>;
}

export function cssVariableName(path: readonly string[]): string {
  return `--${CSS_PREFIX}-${path.join("-")}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
