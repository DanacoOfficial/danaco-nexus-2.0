import { embedSvg } from './svg.ts';

/**
 * Ikona macOS wg siatki Apple (macOS 11+): płótno 1024×1024, kształt 824×824 wyśrodkowany (margines 100),
 * cień rzucany w dół: przesunięcie 10 px, rozmycie 10 px, czerń 30%. Logo źródłowe jest już zaokrąglonym kafelkiem,
 * więc skalujemy je do obszaru kształtu.
 */
export function macosIconSvg(logoSvg: string): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
  <defs>
    <filter id="macos-shadow" x="-10%" y="-10%" width="120%" height="130%">
      <feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#000000" flood-opacity="0.3"/>
    </filter>
  </defs>
  <g filter="url(#macos-shadow)">${embedSvg(logoSvg, 'mac', 100, 100, 824)}</g>
</svg>`;
}
