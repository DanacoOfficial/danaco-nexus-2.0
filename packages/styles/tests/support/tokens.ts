import { join } from "node:path";
import { formatTokensCss } from "../../../design-tokens/src/generator/css.ts";
import { loadTokenSet } from "../../../design-tokens/src/generator/load.ts";

const TOKEN_SOURCES = join(import.meta.dirname, "..", "..", "..", "design-tokens", "tokens");

/** Nazwy zmiennych `--nx-*` zdefiniowanych przez generator tokenów. */
export async function definedTokenNames(): Promise<Set<string>> {
  const css = formatTokensCss(await loadTokenSet(TOKEN_SOURCES));
  return new Set([...css.matchAll(/(--nx-[\w-]+)\s*:/g)].map((match) => match[1] ?? ""));
}
