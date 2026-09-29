import { cssVariableName, THEMES, type ResolvedToken, type ThemeName } from './types.ts';

function toCamelCase(path: readonly string[]): string {
  return path
    .join('-')
    .replace(/-([a-z0-9])/g, (_match: string, char: string) => char.toUpperCase());
}

function objectLiteral(tokens: readonly ResolvedToken[], indent: string): string {
  return tokens
    .map(
      (token) =>
        `${indent}${JSON.stringify(toCamelCase(token.path))}: ${JSON.stringify(token.value)},`,
    )
    .join('\n');
}

/**
 * Moduł TypeScript: wartości tokenów per motyw oraz nazwy zmiennych CSS
 * (komponenty używają zmiennych, wartości służą testom i generowaniu obrazów).
 */
export function formatTypeScript(
  core: readonly ResolvedToken[],
  themes: Readonly<Record<ThemeName, readonly ResolvedToken[]>>,
): string {
  const themeBlocks = THEMES.map(
    (theme) => `  ${theme}: {\n${objectLiteral(themes[theme], '    ')}\n  },`,
  ).join('\n');
  const variables = [...core, ...themes.light]
    .map(
      (token) =>
        `  ${JSON.stringify(toCamelCase(token.path))}: ${JSON.stringify(`var(${cssVariableName(token.path)})`)},`,
    )
    .join('\n');
  return `/* Plik generowany z @nexus/tokens — nie edytować ręcznie. */
export const themeNames = ${JSON.stringify(THEMES)} as const;
export type ThemeName = (typeof themeNames)[number];

export const core = {
${objectLiteral(core, '  ')}
} as const;

export const themes = {
${themeBlocks}
} as const satisfies Record<ThemeName, Record<string, string>>;

export const cssVar = {
${variables}
} as const;
`;
}
