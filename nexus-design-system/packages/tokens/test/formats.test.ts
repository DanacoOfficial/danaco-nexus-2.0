import { describe, expect, it } from 'vitest';
import { tokenValueToCss } from '../src/formats/values.ts';
import { formatThemesCss } from '../src/formats/css.ts';
import { formatTypeScript } from '../src/formats/typescript.ts';
import { formatChromiumColorHeader } from '../src/formats/chromium.ts';
import { cssVariableName, type ResolvedToken, type ThemeName } from '../src/formats/types.ts';

const px = (value: number) => ({ value, unit: 'px' });

describe('tokenValueToCss', () => {
  it('zamienia wartości wszystkich obsługiwanych typów', () => {
    expect(tokenValueToCss('color', '#ABCDEF', 'c')).toBe('#abcdef');
    expect(tokenValueToCss('dimension', px(12), 'd')).toBe('12px');
    expect(tokenValueToCss('dimension', px(0), 'd')).toBe('0');
    expect(tokenValueToCss('duration', { value: 0, unit: 'ms' }, 't')).toBe('0ms');
    expect(tokenValueToCss('number', 1.5, 'n')).toBe('1.5');
    expect(tokenValueToCss('fontWeight', 600, 'w')).toBe('600');
    expect(tokenValueToCss('fontFamily', ['Inter', 'system-ui'], 'f')).toBe("'Inter', system-ui");
    expect(tokenValueToCss('fontFamily', 'monospace', 'f')).toBe('monospace');
    expect(tokenValueToCss('cubicBezier', [0.2, 0, 0, 1], 'e')).toBe('cubic-bezier(0.2, 0, 0, 1)');
  });

  it('składa cienie jedno- i wielowarstwowe', () => {
    const layer = {
      color: '#00000033',
      offsetX: px(0),
      offsetY: px(2),
      blur: px(8),
      spread: px(0),
    };
    expect(tokenValueToCss('shadow', layer, 's')).toBe('0 2px 8px 0 #00000033');
    expect(tokenValueToCss('shadow', [layer, { ...layer, inset: true }], 's')).toBe(
      '0 2px 8px 0 #00000033, inset 0 2px 8px 0 #00000033',
    );
  });

  it('zgłasza błędne wartości z kontekstem tokenu', () => {
    expect(() => tokenValueToCss('color', 5, 'bg.x')).toThrow('bg.x: kolor musi być tekstem');
    expect(() => tokenValueToCss('dimension', 5, 'space.x')).toThrow('space.x: oczekiwano obiektu');
    expect(() => tokenValueToCss('dimension', null, 'space.x')).toThrow('oczekiwano obiektu');
    expect(() => tokenValueToCss('duration', '1s', 'm')).toThrow('oczekiwano obiektu');
    expect(() => tokenValueToCss('number', '1', 'n')).toThrow('oczekiwano liczby');
    expect(() => tokenValueToCss('fontFamily', 3, 'f')).toThrow('oczekiwano listy');
    expect(() => tokenValueToCss('cubicBezier', [1, 2], 'e')).toThrow('czterech liczb');
    expect(() => tokenValueToCss('cubicBezier', 'ease', 'e')).toThrow('czterech liczb');
    expect(() => tokenValueToCss('gradient', [], 'g')).toThrow('nieobsługiwany typ');
  });
});

const token = (path: string, type: string, value: string): ResolvedToken => ({
  path: path.split('.'),
  type,
  value,
});

function sampleThemes(): Record<ThemeName, ResolvedToken[]> {
  const theme = (canvas: string): ResolvedToken[] => [
    token('bg.canvas', 'color', canvas),
    token('accent.default', 'color', '#4f3fe080'),
    token('shadow.1', 'shadow', '0 1px 2px 0 #0000000f'),
  ];
  return {
    light: theme('#ffffff'),
    dark: theme('#121118'),
    amoled: theme('#000000'),
    midnight: theme('#0b1020'),
  };
}

const core = [
  token('space.3', 'dimension', '8px'),
  token('motion.duration.fast', 'duration', '120ms'),
  token('motion.easing.standard', 'cubicBezier', 'cubic-bezier(0.2, 0, 0, 1)'),
];

describe('formatThemesCss', () => {
  const css = formatThemesCss(core, sampleThemes());

  it('umieszcza tokeny bazowe i motyw jasny w :root, pozostałe motywy w [data-theme]', () => {
    expect(css).toMatch(/:root \{\n {2}color-scheme: light;\n {2}--nx-space-3: 8px;/);
    expect(css).toContain(
      "[data-theme='amoled'] {\n  color-scheme: dark;\n  --nx-bg-canvas: #000000;",
    );
    expect(css).toContain("[data-theme='light'] {\n  color-scheme: light;");
  });

  it('stosuje motyw ciemny z preferencji systemu tylko bez jawnego wyboru', () => {
    expect(css).toContain(
      ':root:not([data-theme]) {\n    color-scheme: dark;\n    --nx-bg-canvas: #121118;',
    );
  });

  it('zeruje wyłącznie czasy trwania ruchu przy prefers-reduced-motion', () => {
    const reduced = css.slice(css.indexOf('prefers-reduced-motion'));
    expect(reduced).toContain('--nx-motion-duration-fast: 0ms;');
    expect(reduced).not.toContain('easing');
  });

  it('nazywa zmienne z prefiksem nx', () => {
    expect(cssVariableName(['bg', 'surface-raised'])).toBe('--nx-bg-surface-raised');
  });
});

describe('formatTypeScript', () => {
  it('eksportuje wartości motywów i odwołania do zmiennych CSS', () => {
    const ts = formatTypeScript(core, sampleThemes());
    expect(ts).toContain('"bgCanvas": "#121118",');
    expect(ts).toContain('"motionDurationFast": "120ms",');
    expect(ts).toContain('"accentDefault": "var(--nx-accent-default)",');
    expect(ts).toContain(
      'export const themeNames = ["light","dark","amoled","midnight"] as const;',
    );
  });
});

describe('formatChromiumColorHeader', () => {
  it('generuje strukturę ThemeColors i stałe dla czterech motywów', () => {
    const header = formatChromiumColorHeader(sampleThemes());
    expect(header).toContain('  SkColor bg_canvas;\n  SkColor accent_default;\n};');
    expect(header).toContain('inline constexpr ThemeColors kMidnightTheme = {');
    expect(header).toContain('.accent_default = SkColorSetARGB(0x80, 0x4F, 0x3F, 0xE0),');
    expect(header).toContain('.bg_canvas = SkColorSetARGB(0xFF, 0x00, 0x00, 0x00),');
    expect(header).not.toContain('shadow');
  });

  it('odrzuca motyw z innym zestawem kolorów', () => {
    const themes = sampleThemes();
    themes.dark = themes.dark.filter((entry) => entry.path[0] !== 'accent');
    expect(() => formatChromiumColorHeader(themes)).toThrow('Motyw dark ma inny zestaw kolorów');
  });

  it('odrzuca kolor w formacie nieobsługiwanym przez SkColor', () => {
    const themes = sampleThemes();
    themes.light = [
      token('bg.canvas', 'color', '#fff'),
      token('accent.default', 'color', '#000000'),
    ];
    expect(() => formatChromiumColorHeader(themes)).toThrow('bg.canvas: kolor Chromium wymaga');
  });
});
