import { pngSize } from './raster.ts';

/**
 * Plik ICO z obrazami PNG (format obsługiwany od Windows Vista).
 * Nagłówek ICONDIR (6 B) + ICONDIRENTRY (16 B na obraz) + dane PNG.
 * Szerokość/wysokość 256 zapisuje się w nagłówku jako 0.
 */
export function encodeIco(pngs: readonly Buffer[]): Buffer {
  if (pngs.length === 0) throw new Error('ICO wymaga co najmniej jednego obrazu');
  const header = Buffer.alloc(6);
  header.writeUInt16LE(0, 0);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(pngs.length, 4);
  const entries: Buffer[] = [];
  let offset = 6 + 16 * pngs.length;
  for (const png of pngs) {
    const { width, height } = pngSize(png);
    if (width > 256 || height > 256)
      throw new Error(`Obraz ICO ${width}×${height} przekracza 256 px`);
    const entry = Buffer.alloc(16);
    entry.writeUInt8(width === 256 ? 0 : width, 0);
    entry.writeUInt8(height === 256 ? 0 : height, 1);
    entry.writeUInt8(0, 2);
    entry.writeUInt8(0, 3);
    entry.writeUInt16LE(1, 4);
    entry.writeUInt16LE(32, 6);
    entry.writeUInt32LE(png.length, 8);
    entry.writeUInt32LE(offset, 12);
    entries.push(entry);
    offset += png.length;
  }
  return Buffer.concat([header, ...entries, ...pngs]);
}
