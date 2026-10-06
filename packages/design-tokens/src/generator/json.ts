import { THEMES } from "../index.ts";
import { cssVariableName, type ResolvedToken, type TokenSet } from "./types.ts";

function byVariable(tokens: readonly ResolvedToken[]): Record<string, string> {
  return Object.fromEntries(tokens.map((token) => [cssVariableName(token.path), token.value]));
}

/** Wartości po rozwiązaniu odwołań, kluczowane nazwami zmiennych CSS (`--nx-…`). */
export function formatResolvedJson(set: TokenSet): string {
  const themes = Object.fromEntries(THEMES.map((theme) => [theme, byVariable(set.themes[theme])]));
  return `${JSON.stringify({ core: byVariable(set.core), themes }, null, 2)}\n`;
}
