import { THEMES, type ResolvedToken, type ThemeName } from './types.ts';

function cppIdentifier(path: readonly string[]): string {
  return path
    .join('_')
    .replace(/-/g, '_')
    .replace(/[^a-z0-9_]/gi, '');
}

function hexToSkColor(hex: string, context: string): string {
  const digits = hex.slice(1);
  if (!/^[0-9a-f]{6}([0-9a-f]{2})?$/i.test(digits)) {
    throw new Error(`${context}: kolor Chromium wymaga #rrggbb lub #rrggbbaa, otrzymano ${hex}`);
  }
  const rgb = digits.slice(0, 6).toUpperCase();
  const alpha = digits.length === 8 ? digits.slice(6, 8).toUpperCase() : 'FF';
  return `SkColorSetARGB(0x${alpha}, 0x${rgb.slice(0, 2)}, 0x${rgb.slice(2, 4)}, 0x${rgb.slice(4, 6)})`;
}

/**
 * Nagłówek C++ z kolorami semantycznymi motywów dla mikserów kolorów Chromium
 * (`nexus/browser/ui/color/nexus_color_mixer.cc`). Struktura ma jedno pole na token koloru,
 * więc brak tokenu w którymkolwiek motywie jest błędem kompilacji generatora, a nie przeglądarki.
 */
export function formatChromiumColorHeader(
  themes: Readonly<Record<ThemeName, readonly ResolvedToken[]>>,
): string {
  const colorTokens = (theme: ThemeName): ResolvedToken[] =>
    themes[theme].filter((token) => token.type === 'color');
  const fields = colorTokens('light').map((token) => cppIdentifier(token.path));
  for (const theme of THEMES) {
    const names = colorTokens(theme).map((token) => cppIdentifier(token.path));
    if (names.join() !== fields.join()) {
      throw new Error(`Motyw ${theme} ma inny zestaw kolorów niż light`);
    }
  }
  const instances = THEMES.map((theme) => {
    const values = colorTokens(theme)
      .map(
        (token) =>
          `    .${cppIdentifier(token.path)} = ${hexToSkColor(token.value, token.path.join('.'))},`,
      )
      .join('\n');
    const constant = `k${theme.charAt(0).toUpperCase()}${theme.slice(1)}Theme`;
    return `inline constexpr ThemeColors ${constant} = {\n${values}\n};`;
  }).join('\n\n');
  return `// Plik generowany z @nexus/tokens — nie edytować ręcznie.
#ifndef NEXUS_BROWSER_UI_COLOR_NEXUS_THEME_TOKENS_H_
#define NEXUS_BROWSER_UI_COLOR_NEXUS_THEME_TOKENS_H_

#include "third_party/skia/include/core/SkColor.h"

namespace nexus::tokens {

struct ThemeColors {
${fields.map((field) => `  SkColor ${field};`).join('\n')}
};

${instances}

}  // namespace nexus::tokens

#endif  // NEXUS_BROWSER_UI_COLOR_NEXUS_THEME_TOKENS_H_
`;
}
