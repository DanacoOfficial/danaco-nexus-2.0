import StyleDictionary from 'style-dictionary';
import type { TransformedToken } from 'style-dictionary/types';
import { THEMES, type ResolvedToken, type ThemeName } from './formats/types.ts';
import { tokenValueToCss } from './formats/values.ts';

export interface ResolvedTokenSet {
  readonly core: ResolvedToken[];
  readonly themes: Record<ThemeName, ResolvedToken[]>;
}

const CORE_ROOTS = new Set(['color', 'font', 'space', 'radius', 'z-index', 'motion']);

function isCoreToken(token: ResolvedToken): boolean {
  return CORE_ROOTS.has(String(token.path[0]));
}

function toResolved(token: TransformedToken): ResolvedToken {
  // W trybie DTCG Style Dictionary zawsze wypełnia $type (także dziedziczony z grupy) i $value.
  const type = String(token.$type);
  return {
    path: token.path,
    type,
    value: tokenValueToCss(type, token.$value, token.path.join('.')),
  };
}

/**
 * Style Dictionary rozwiązuje odwołania (`{shadow.2}`) w obrębie tokenów bazowych i jednego motywu.
 * Wartości zamieniamy na CSS własną funkcją, bo format W3C 2025.10 (obiekty `{ value, unit }`)
 * nie jest obsługiwany przez wbudowane transformacje.
 */
export async function resolveTokens(sourceDir: string): Promise<ResolvedTokenSet> {
  const themes = {} as Record<ThemeName, ResolvedToken[]>;
  let core: ResolvedToken[] = [];
  for (const theme of THEMES) {
    const dictionary = new StyleDictionary({
      source: [`${sourceDir}/core/*.json`, `${sourceDir}/themes/${theme}.json`],
      usesDtcg: true,
      log: { verbosity: 'silent', warnings: 'disabled' },
      platforms: { resolved: { transforms: [] } },
    });
    const platform = await dictionary.getPlatformTokens('resolved');
    const tokens = platform.allTokens.map(toResolved);
    themes[theme] = tokens.filter((token) => !isCoreToken(token));
    if (theme === 'light') {
      core = tokens.filter(isCoreToken);
    }
  }
  return { core, themes };
}
