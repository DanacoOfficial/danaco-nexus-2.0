/**
 * Geometria sygnetu Nexus One w systemie znaku Danaco Nexus (ADR-0046): kafel-superelipsa n = 4,6
 * wypełniony gradientem Laguna 135° z blaskiem, biały glif o grubości 12 j. z półkolistymi zakończeniami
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

/** Przystanki gradientu Laguna — własny gradient Nexus One; Iris na końcu wiąże go z Aurorą rodziny. */
export const LAGUNA_STOPS = [
  [0, '#16DDAB'],
  [0.4, '#12A4C9'],
  [0.75, '#1761FF'],
  [1, '#5932FF'],
] as const;

export type DirectionName = 'satellite' | 'arch-one' | 'tab' | 'orbit' | 'monogram';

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

const polar = (cx: number, cy: number, radius: number, degrees: number) => {
  const angle = (degrees * Math.PI) / 180;
  return { x: round(cx + radius * Math.cos(angle)), y: round(cy + radius * Math.sin(angle)) };
};
const point = (cx: number, cy: number, radius: number, degrees: number) => {
  const { x, y } = polar(cx, cy, radius, degrees);
  return `${x} ${y}`;
};

/**
 * Pierścień „o” z przerwą i punktem w przerwie. Oś R `axis`, grubość `2 × cap` (półkoliste zakończenia r `cap`),
 * punkt r `dot` na osi pod kątem `gapAngle` (0° = godz. 3, kąty rosną zgodnie z ruchem wskazówek zegara),
 * odstęp `clearance` między zakończeniem a punktem. Kontury zgodnie z ruchem wskazówek zegara, bez nakładania.
 */
export function satellitePath(
  cx: number,
  cy: number,
  axis: number,
  cap: number,
  dot: number,
  clearance: number,
  gapAngle: number,
): string {
  const half = (2 * Math.asin((cap + clearance + dot) / (2 * axis)) * 180) / Math.PI;
  const start = gapAngle + half;
  const end = gapAngle + 360 - half;
  const outer = axis + cap;
  const inner = axis - cap;
  const ring =
    `M${point(cx, cy, outer, start)}A${outer} ${outer} 0 1 1 ${point(cx, cy, outer, end)}` +
    `A${cap} ${cap} 0 0 1 ${point(cx, cy, inner, end)}` +
    `A${inner} ${inner} 0 1 0 ${point(cx, cy, inner, start)}` +
    `A${cap} ${cap} 0 0 1 ${point(cx, cy, outer, start)}Z`;
  const { x, y } = polar(cx, cy, axis, gapAngle);
  const circle = `M${round(x - dot)} ${y}A${dot} ${dot} 0 1 1 ${round(x + dot)} ${y}A${dot} ${dot} 0 1 1 ${round(x - dot)} ${y}Z`;
  return ring + circle;
}

/**
 * Glify kierunków. `satellite` (wybrany, ADR-0046): „o” na osi R 19 jak łuk znaku macierzystego (krawędzie R 25
 * i R 13), przerwa na 45° (godz. 1:30) z punktem r 6,5 rodziny, odstęp 3,5 j. Pozostałe — kierunki z ADR-0019.
 * Środek łuku (42; 41) — 1 j. nad środkiem kafla, jak w znaku Danaco Nexus;
 * oś łuku R 19, krawędzie R 25 i R 13, nogi 17–29 i 55–67.
 */
export const GLYPHS: Record<DirectionName, Glyph> = {
  // „o” przeglądarki jako orbita, punkt Nexusa (AI) jako satelita w jej przerwie.
  satellite: { path: satellitePath(42, 42, 19, 6, 6.5, 3.5, -45), fillRule: 'evenodd' },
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
 * Danaco Nexus: kafel n = 3,6, pierścień grubości 2 px na osi R 4 (krawędzie 5 i 3 px) ze środkiem przesuniętym
 * w lewo w dół, punkt r 1,35 px w przerwie z odstępem 1,4 px. Zmniejszony sygnet wzorcowy zlewa punkt z pierścieniem.
 */
export function smallSymbolSvg(): string {
  const tile = superellipsePath(16, 3.6);
  const glyph = satellitePath(7.25, 8.75, 4, 1, 1.35, 1.4, -45);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" role="img" aria-label="Nexus One">${defs('n16')}<path fill="url(#n16a)" d="${tile}"/><path fill="url(#n16b)" d="${tile}"/><path fill="#FFFFFF" fill-rule="evenodd" d="${glyph}"/></svg>\n`;
}

function defs(prefix: string): string {
  const stops = LAGUNA_STOPS.map(
    ([offset, color]) => `<stop offset="${offset}" stop-color="${color}"/>`,
  ).join('');
  return `<defs><linearGradient id="${prefix}a" x1="0" y1="0" x2="1" y2="1">${stops}</linearGradient><radialGradient id="${prefix}b" cx="0.25" cy="0.12" r="0.75"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.3"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient></defs>`;
}

const OPEN = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${TILE_SIZE} ${TILE_SIZE}" role="img" aria-label="Nexus One">`;

/** Sygnet pełnobarwny: kafel Laguna z blaskiem i białym glifem. Kafel nie zależy od motywu. */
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
