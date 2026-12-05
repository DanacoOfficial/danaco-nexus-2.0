// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { join } from "node:path";
import { formatTokensCss } from "../../../design-tokens/src/generator/css.ts";
import { loadTokenSet } from "../../../design-tokens/src/generator/load.ts";

const TOKEN_SOURCES = join(import.meta.dirname, "..", "..", "..", "design-tokens", "tokens");

/** Nazwy zmiennych `--nx-*` zdefiniowanych przez generator tokenów. */
export async function definedTokenNames(): Promise<Set<string>> {
  const css = formatTokensCss(await loadTokenSet(TOKEN_SOURCES));
  return new Set([...css.matchAll(/(--nx-[\w-]+)\s*:/g)].map((match) => match[1] ?? ""));
}
