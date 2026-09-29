/** Operacje na tekście SVG potrzebne do składania ikon i makiet z plików źródłowych. */

const VIEWBOX_PATTERN = /viewBox="([-\d.\s]+)"/;

export function readViewBox(svg: string): [number, number, number, number] {
  const match = VIEWBOX_PATTERN.exec(svg);
  if (!match?.[1]) throw new Error('SVG nie ma atrybutu viewBox');
  const numbers = match[1].trim().split(/\s+/).map(Number);
  if (numbers.length !== 4 || numbers.some((value) => Number.isNaN(value))) {
    throw new Error(`Nieprawidłowy viewBox: ${match[1]}`);
  }
  return numbers as [number, number, number, number];
}

/**
 * Zwraca zawartość SVG jako grupę do osadzenia w innym SVG. Identyfikatory (gradienty) dostają prefiks,
 * żeby kilka kopii logo w jednej makiecie nie kolidowało ze sobą.
 */
export function embedSvg(svg: string, prefix: string, x: number, y: number, size: number): string {
  const [minX, minY, width, height] = readViewBox(svg);
  const inner = svg
    .replace(/^[\s\S]*?<svg[^>]*>/, '')
    .replace(/<\/svg>\s*$/, '')
    .replace(/id="([^"]+)"/g, `id="${prefix}-$1"`)
    .replace(/url\(#([^)]+)\)/g, `url(#${prefix}-$1)`);
  const scale = size / Math.max(width, height);
  return `<g transform="translate(${x} ${y}) scale(${scale}) translate(${-minX} ${-minY})">${inner}</g>`;
}
