// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import type { Theme } from "../index.ts";

export const CSS_PREFIX = "nx";

export interface ResolvedToken {
  readonly path: readonly string[];
  /** Typ DTCG tokenu, np. `color`, `dimension`, `shadow`. */
  readonly type: string;
  /** Wartość po rozwiązaniu wszystkich odwołań. */
  readonly value: string;
  /** Wartość z odwołaniami zapisanymi jako `var(--nx-…)`; równa `value`, gdy token nie jest odwołaniem. */
  readonly reference: string;
}

export interface TokenSet {
  /** Tokeny niezależne od motywu: skale, typografia, ruch, układ, marka. */
  readonly core: readonly ResolvedToken[];
  /** Role semantyczne każdego motywu. */
  readonly themes: Readonly<Record<Theme, readonly ResolvedToken[]>>;
}

export function cssVariableName(path: readonly string[]): string {
  return `--${CSS_PREFIX}-${path.join("-")}`;
}
