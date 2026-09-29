import { embedSvg } from './svg.ts';

export type BrandTheme = 'light' | 'dark';

const PALETTE = {
  light: { background: '#f7f7fb', text: '#16151f', muted: '#4e4c63' },
  dark: { background: '#121118', text: '#f2f1f8', muted: '#b9b7cb' },
} as const;

function escapeXml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/** Logo poziome: sygnet + nazwa produktu. Wysokość sygnetu = 1,6 × wysokość wersalików. */
export function lockupSvg(symbolSvg: string, theme: BrandTheme, name = 'Nexus One'): string {
  const colors = PALETTE[theme];
  const width = 120 + name.length * 46;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} 100">
  ${embedSvg(symbolSvg, 'lockup', 0, 10, 80)}
  <text x="104" y="68" font-family="Inter" font-weight="600" font-size="56" letter-spacing="-1" fill="${colors.text}">${escapeXml(name)}</text>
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
      : `<text x="${width / 2}" y="${titleY + Math.round(fontSize * 1.1)}" text-anchor="middle" font-family="Inter" font-weight="600" font-size="${Math.round(fontSize * 0.45)}" fill="${colors.muted}">${escapeXml(tagline)}</text>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}">
  <rect width="${width}" height="${height}" fill="${colors.background}"/>
  ${embedSvg(symbolSvg, 'splash', Math.round((width - symbolSize) / 2), symbolY, symbolSize)}
  <text x="${width / 2}" y="${titleY}" text-anchor="middle" font-family="Inter" font-weight="600" font-size="${fontSize}" letter-spacing="-1" fill="${colors.text}">Nexus One</text>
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
      const tab = `<rect x="${tabX}" y="${y + 70}" width="240" height="36" rx="8" fill="${theme === 'light' ? '#ffffff' : '#24232e'}"/>
        ${embedSvg(svg, `${direction.name}-${theme}-tab`, tabX + 12, y + 80, 16)}
        <text x="${tabX + 38}" y="${y + 93}" font-family="Inter" font-size="13" fill="${colors.text}">Nowa karta</text>`;
      const dock = `<rect x="${tabX}" y="${y + 126}" width="240" height="64" rx="16" fill="${theme === 'light' ? '#dcdbe7' : '#2c2b38'}"/>
        ${embedSvg(svg, `${direction.name}-${theme}-dock`, tabX + 96, y + 134, 48)}`;
      return `<rect x="${x}" y="${y}" width="600" height="${rowHeight}" fill="${colors.background}"/>
        <text x="${x + 24}" y="${y + 36}" font-family="Inter" font-weight="600" font-size="18" fill="${colors.text}">${escapeXml(direction.name)} · ${theme}</text>
        ${icons.join('\n')}${tab}${dock}`;
    });
    return cells.join('\n');
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${rowHeight * directions.length}">${rows.join('\n')}</svg>`;
}
