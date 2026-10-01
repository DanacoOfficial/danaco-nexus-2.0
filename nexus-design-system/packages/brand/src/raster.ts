import { Resvg } from '@resvg/resvg-js';
import { fileURLToPath } from 'node:url';

// Statyczne instancje Figtree (resvg nie obsługuje osi wagi kroju zmiennego).
const FONT_FILES = ['Figtree-Medium.ttf', 'Figtree-Bold.ttf'].map((name) =>
  fileURLToPath(new URL(`../fonts/${name}`, import.meta.url)),
);

/** Rasteryzuje SVG do PNG o zadanej szerokości (wysokość wynika z proporcji viewBox). */
export function renderPng(svg: string, width: number): Buffer {
  if (!Number.isInteger(width) || width <= 0) {
    throw new Error(`Szerokość musi być dodatnią liczbą całkowitą, otrzymano ${width}`);
  }
  const resvg = new Resvg(svg, {
    fitTo: { mode: 'width', value: width },
    font: { fontFiles: FONT_FILES, loadSystemFonts: false, defaultFontFamily: 'Figtree' },
  });
  return resvg.render().asPng();
}

/** Odczytuje wymiary z nagłówka IHDR pliku PNG. */
export function pngSize(png: Buffer): { width: number; height: number } {
  const signature = '89504e470d0a1a0a';
  if (png.subarray(0, 8).toString('hex') !== signature) {
    throw new Error('To nie jest plik PNG');
  }
  return { width: png.readUInt32BE(16), height: png.readUInt32BE(20) };
}
