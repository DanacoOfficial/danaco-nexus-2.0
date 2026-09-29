/** Token po rozwiązaniu odwołań i transformacjach wartości do postaci CSS. */
export interface ResolvedToken {
  /** Ścieżka w drzewie tokenów, np. `['bg', 'canvas']`. */
  readonly path: readonly string[];
  /** Typ DTCG (`color`, `dimension`, `shadow` …). */
  readonly type: string;
  /** Wartość gotowa do CSS (np. `12px`, `cubic-bezier(0.2, 0, 0, 1)`). */
  readonly value: string;
}

export const THEMES = ['light', 'dark', 'amoled', 'midnight'] as const;
export type ThemeName = (typeof THEMES)[number];

export const CSS_PREFIX = 'nx';

export function cssVariableName(path: readonly string[]): string {
  return `--${CSS_PREFIX}-${path.join('-')}`;
}
