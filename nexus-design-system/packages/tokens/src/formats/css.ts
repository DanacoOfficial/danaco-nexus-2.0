import { cssVariableName, type ResolvedToken, type ThemeName } from './types.ts';

const HEADER = '/* Plik generowany z @nexus/tokens — nie edytować ręcznie. */';

function declarations(tokens: readonly ResolvedToken[], indent: string): string {
  return tokens
    .map((token) => `${indent}${cssVariableName(token.path)}: ${token.value};`)
    .join('\n');
}

/**
 * Jeden arkusz dla wszystkich motywów:
 * - `:root` — tokeny wspólne i motyw jasny (domyślny),
 * - `[data-theme="…"]` — motywy jawnie wybrane,
 * - `prefers-color-scheme: dark` — motyw ciemny, gdy strona nie wymusza motywu,
 * - `prefers-reduced-motion: reduce` — czasy trwania animacji zerowane (ruch zastąpiony zmianą natychmiastową).
 */
export function formatThemesCss(
  core: readonly ResolvedToken[],
  themes: Readonly<Record<ThemeName, readonly ResolvedToken[]>>,
): string {
  const reducedMotion = core.filter(
    (token) => token.type === 'duration' && token.path[0] === 'motion',
  );
  const blocks = [
    HEADER,
    `:root {\n  color-scheme: light;\n${declarations(core, '  ')}\n${declarations(themes.light, '  ')}\n}`,
    `@media (prefers-color-scheme: dark) {\n  :root:not([data-theme]) {\n    color-scheme: dark;\n${declarations(themes.dark, '    ')}\n  }\n}`,
  ];
  for (const theme of ['light', 'dark', 'amoled', 'midnight'] as const) {
    const scheme = theme === 'light' ? 'light' : 'dark';
    blocks.push(
      `[data-theme='${theme}'] {\n  color-scheme: ${scheme};\n${declarations(themes[theme], '  ')}\n}`,
    );
  }
  blocks.push(
    `@media (prefers-reduced-motion: reduce) {\n  :root {\n${reducedMotion
      .map((token) => `    ${cssVariableName(token.path)}: 0ms;`)
      .join('\n')}\n  }\n}`,
  );
  return `${blocks.join('\n\n')}\n`;
}
