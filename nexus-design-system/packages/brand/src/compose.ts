import { embedSvg } from './svg.ts';

export type BrandTheme = 'light' | 'dark';

/**
 * Barwy układów logo wg rodziny Danaco Nexus (jak Nexus Mail, ADR-0046): `text` — słowo marki „nexus” (Bold 700),
 * `umbrella` — nazwa produktu („one”, Medium 500, rola słowa „danaco” w znaku macierzystym), `muted` — hasło.
 */
const PALETTE = {
  light: {
    background: '#F9FAFE',
    text: '#1D1B22',
    umbrella: '#787B87',
    muted: '#595D69',
    surface: '#FFFFFF',
    dock: '#E4E6EE',
  },
  dark: {
    background: '#0D0F17',
    text: '#F9FAFE',
    umbrella: '#9A9EA9',
    muted: '#9A9EA9',
    surface: '#1B1E28',
    dock: '#292C37',
  },
} as const;

const FONT = 'font-family="Figtree"';
/** Światło −25/1000 em jak w logotypie Danaco Nexus. */
const tracking = (fontSize: number) => `letter-spacing="${-(fontSize * 0.025).toFixed(2)}"`;

/** Napis małymi literami: słowo marki „nexus” Bold w barwie tekstu, nazwa produktu Medium w barwie drugorzędnej. */
function wordmark(name: string, theme: BrandTheme): string {
  const colors = PALETTE[theme];
  const [brand = '', ...rest] = name.toLowerCase().split(' ');
  const product =
    rest.length === 0
      ? ''
      : `<tspan font-weight="500" fill="${colors.umbrella}"> ${escapeXml(rest.join(' '))}</tspan>`;
  return `<tspan font-weight="700" fill="${colors.text}">${escapeXml(brand)}</tspan>${product}`;
}

function escapeXml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/** Logo poziome: sygnet + nazwa produktu. Wysokość sygnetu = 1,6 × wysokość wersalików. */
export function lockupSvg(symbolSvg: string, theme: BrandTheme, name = 'nexus one'): string {
  const width = 124 + name.length * 30;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} 100">
  ${embedSvg(symbolSvg, 'lockup', 0, 10, 80)}
  <text x="104" y="67" ${FONT} font-size="56" ${tracking(56)}>${wordmark(name, theme)}</text>
</svg>`;
}

/** Ekran powitalny / baner: sygnet i nazwa wyśrodkowane, opcjonalne hasło pod spodem. */
export function splashSvg(
  symbolSvg: string,
  width: number,
  height: number,
  theme: BrandTheme,
  tagline?: string,
): string {
  const colors = PALETTE[theme];
  const unit = Math.min(width, height);
  const symbolSize = Math.round(unit * 0.28);
  const fontSize = Math.round(unit * 0.09);
  const symbolY = Math.round(height / 2 - symbolSize * (tagline === undefined ? 0.75 : 0.95));
  const titleY = symbolY + symbolSize + Math.round(fontSize * 1.25);
  const taglineText =
    tagline === undefined
      ? ''
      : `<text x="${width / 2}" y="${titleY + Math.round(fontSize * 1.1)}" text-anchor="middle" ${FONT} font-weight="500" font-size="${Math.round(fontSize * 0.45)}" fill="${colors.muted}">${escapeXml(tagline)}</text>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}">
  <rect width="${width}" height="${height}" fill="${colors.background}"/>
  ${embedSvg(symbolSvg, 'splash', Math.round((width - symbolSize) / 2), symbolY, symbolSize)}
  <text x="${width / 2}" y="${titleY}" text-anchor="middle" ${FONT} font-size="${fontSize}" ${tracking(fontSize)}>${wordmark('nexus one', theme)}</text>
  ${taglineText}
</svg>`;
}

export interface DirectionPreview {
  readonly name: string;
  readonly light: string;
  readonly dark: string;
}

/**
 * Makieta porównawcza kierunków logo: każdy kierunek w 16/32/64/128 px na tle jasnym i ciemnym,
 * w atrapie paska kart (16 px — favicon karty) i paska zadań/Docka (48 px).
 */
export function directionsMockupSvg(directions: readonly DirectionPreview[]): string {
  const rowHeight = 220;
  const width = 1200;
  const rows = directions.map((direction, index) => {
    const y = index * rowHeight;
    const cells = (['light', 'dark'] as const).map((theme, column) => {
      const x = column * 600;
      const colors = PALETTE[theme];
      const svg = direction[theme];
      const sizes = [16, 32, 64, 128];
      let cursor = x + 24;
      const icons = sizes.map((size, sizeIndex) => {
        const icon = embedSvg(
          svg,
          `${direction.name}-${theme}-${sizeIndex}`,
          cursor,
          y + 60 + (128 - size),
          size,
        );
        cursor += size + 20;
        return icon;
      });
      const tabX = x + 330;
      const tab = `<rect x="${tabX}" y="${y + 70}" width="240" height="36" rx="8" fill="${colors.surface}"/>
        ${embedSvg(svg, `${direction.name}-${theme}-tab`, tabX + 12, y + 80, 16)}
        <text x="${tabX + 38}" y="${y + 93}" ${FONT} font-weight="500" font-size="13" fill="${colors.text}">Nowa karta</text>`;
      const dock = `<rect x="${tabX}" y="${y + 126}" width="240" height="64" rx="16" fill="${colors.dock}"/>
        ${embedSvg(svg, `${direction.name}-${theme}-dock`, tabX + 96, y + 134, 48)}`;
      return `<rect x="${x}" y="${y}" width="600" height="${rowHeight}" fill="${colors.background}"/>
        <text x="${x + 24}" y="${y + 36}" ${FONT} font-weight="700" font-size="18" fill="${colors.text}">${escapeXml(direction.name)} · ${theme}</text>
        ${icons.join('\n')}${tab}${dock}`;
    });
    return cells.join('\n');
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${rowHeight * directions.length}">${rows.join('\n')}</svg>`;
}
