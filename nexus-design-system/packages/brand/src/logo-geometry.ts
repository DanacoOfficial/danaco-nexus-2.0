/**
 * Geometria sygnetu Nexus One w systemie znaku Danaco Nexus (ADR-0019): kafel-superelipsa n = 4,6
 * wypełniony gradientem Aurora 135° z blaskiem, biały glif o grubości 12 j. z półkolistymi zakończeniami
 * i punkt r 6,5 j. Pole `viewBox="0 0 84 84"` = kafel od krawędzi do krawędzi (siatka 96 j. minus margines 6).
 * Pliki w `logo/final` i `logo/directions` generuje `scripts/generate-logo.ts`; ręczna edycja jest zabroniona.
 */

export const TILE_SIZE = 84;
export const TILE_EXPONENT = 4.6;

/** Przystanki gradientu Aurora — wartości z `color.brand.*` znaku Danaco Nexus. */
export const AURORA_STOPS = [
  [0, '#FF8A5B'],
  [0.38, '#F2528F'],
  [0.72, '#7B5CFF'],
  [1, '#3BA7FF'],
] as const;

export type DirectionName = 'arch-one' | 'tab' | 'orbit' | 'monogram';

export interface Glyph {
  /** Kontury glifu (wszystkie zgodnie z ruchem wskazówek zegara). */
  readonly path: string;
  /**
   * `evenodd` — kontury się nie nakładają, więc w wersji jednobarwnej glif da się wyciąć z kafla jedną ścieżką.
   * `nonzero` — kontury nakładają się (suma figur); taki glif nie ma wersji jednobarwnej z wycięciem.
   */
  readonly fillRule: 'evenodd' | 'nonzero';
}

const round = (value: number) => Math.round(value * 100) / 100;

/** Superelipsa |x|ⁿ + |y|ⁿ = aⁿ w 192 punktach — próbkowanie generatora znaku Danaco Nexus (`generuj.py`). */
export function superellipsePath(
  size: number = TILE_SIZE,
  exponent: number = TILE_EXPONENT,
): string {
  const half = size / 2;
  const points: string[] = [];
  const steps = 192;
  for (let step = 0; step < steps; step += 1) {
    const angle = (2 * Math.PI * step) / steps;
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const x = half + half * Math.sign(cos) * Math.abs(cos) ** (2 / exponent);
    const y = half + half * Math.sign(sin) * Math.abs(sin) ** (2 / exponent);
    points.push(`${round(x)} ${round(y)}`);
  }
  return `M${points.join('L')}Z`;
}

const DOT = 'M35.5 41A6.5 6.5 0 1 0 48.5 41A6.5 6.5 0 1 0 35.5 41Z';

/**
 * Glify kierunków. Środek łuku (42; 41) — 1 j. nad środkiem kafla, jak w znaku Danaco Nexus;
 * oś łuku R 19, krawędzie R 25 i R 13, nogi 17–29 i 55–67.
 */
export const GLYPHS: Record<DirectionName, Glyph> = {
  // Łuk znaku Danaco Nexus, punkt wydłużony w pionową „jedynkę” do linii stóp: n + 1 = nexus one.
  'arch-one': {
    path:
      'M17 63V41A25 25 0 0 1 67 41V63A6 6 0 0 1 55 63V41A13 13 0 0 0 29 41V63A6 6 0 0 1 17 63Z' +
      'M36 41A6 6 0 0 1 48 41V63A6 6 0 0 1 36 63Z',
    fillRule: 'evenodd',
  },
  // Łuk jako karta przeglądarki stojąca na pasku narzędzi; punkt w środku łuku jak w znaku macierzystym.
  tab: {
    path:
      'M15 57H17V41A25 25 0 0 1 67 41V57H69A6 6 0 0 1 69 69H15A6 6 0 0 1 15 57Z' +
      'M29 57V41A13 13 0 0 1 55 41V57Z' +
      DOT,
    fillRule: 'evenodd',
  },
  // Łuk domknięty w pełny pierścień wokół punktu: sieć zbudowana wokół użytkownika.
  orbit: {
    path:
      'M17 42A25 25 0 1 0 67 42A25 25 0 1 0 17 42Z' +
      'M29 42A13 13 0 1 1 55 42A13 13 0 1 1 29 42Z' +
      'M35.5 42A6.5 6.5 0 1 0 48.5 42A6.5 6.5 0 1 0 35.5 42Z',
    fillRule: 'evenodd',
  },
  // Wersalik N z trzech kresek o grubości łuku 12 j. i półkolistych zakończeniach.
  monogram: {
    path:
      'M17 25A6 6 0 0 1 29 25V59A6 6 0 0 1 17 59Z' +
      'M55 25A6 6 0 0 1 67 25V59A6 6 0 0 1 55 59Z' +
      'M27 20.53L65 54.53A6 6 0 0 1 57 63.47L19 29.47A6 6 0 0 1 27 20.53Z',
    fillRule: 'nonzero',
  },
};

/**
 * Rysunek sygnetu dla 16 px (favicon, najmniejsze ikony systemowe) na siatce pikseli, jak favicon znaku
 * Danaco Nexus: kafel n = 3,6, łuk i „jedynka” po 2 px, odstępy po 2 px, środek łuku (8; 8).
 * Zmniejszony sygnet wzorcowy rozmywa odstępy 7 j. do ułamków piksela.
 */
export function smallSymbolSvg(): string {
  const tile = superellipsePath(16, 3.6);
  const glyph =
    'M3 12V8A5 5 0 0 1 13 8V12A1 1 0 0 1 11 12V8A3 3 0 0 0 5 8V12A1 1 0 0 1 3 12Z' +
    'M7 8A1 1 0 0 1 9 8V12A1 1 0 0 1 7 12Z';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" role="img" aria-label="Nexus One">${defs('n16')}<path fill="url(#n16a)" d="${tile}"/><path fill="url(#n16b)" d="${tile}"/><path fill="#FFFFFF" fill-rule="evenodd" d="${glyph}"/></svg>\n`;
}

function defs(prefix: string): string {
  const stops = AURORA_STOPS.map(
    ([offset, color]) => `<stop offset="${offset}" stop-color="${color}"/>`,
  ).join('');
  return `<defs><linearGradient id="${prefix}a" x1="0" y1="0" x2="1" y2="1">${stops}</linearGradient><radialGradient id="${prefix}b" cx="0.25" cy="0.12" r="0.75"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.3"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient></defs>`;
}

const OPEN = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${TILE_SIZE} ${TILE_SIZE}" role="img" aria-label="Nexus One">`;

/** Sygnet pełnobarwny: kafel Aurora z blaskiem i białym glifem. Kafel nie zależy od motywu. */
export function colorSymbolSvg(glyph: Glyph): string {
  const tile = superellipsePath();
  return `${OPEN}${defs('n1')}<path fill="url(#n1a)" d="${tile}"/><path fill="url(#n1b)" d="${tile}"/><path fill="#FFFFFF" fill-rule="${glyph.fillRule}" d="${glyph.path}"/></svg>\n`;
}

/** Sygnet jednobarwny: kafel z wyciętym glifem, kolor z `currentColor` (druk, grawer, ikony systemowe). */
export function monoSymbolSvg(glyph: Glyph): string {
  if (glyph.fillRule !== 'evenodd')
    throw new Error('Glif z nakładającymi się konturami nie ma wersji z wycięciem');
  return `${OPEN}<path fill="currentColor" fill-rule="evenodd" d="${superellipsePath()}${glyph.path}"/></svg>\n`;
}

/** Sam glif bez kafla: ikony symboliczne (pasek systemowy Linux, szablon macOS). */
export function glyphSvg(glyph: Glyph): string {
  return `${OPEN}<path fill="currentColor" fill-rule="${glyph.fillRule}" d="${glyph.path}"/></svg>\n`;
}
