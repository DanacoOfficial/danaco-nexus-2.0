import { pngSize } from './raster.ts';

/**
 * Typy ICNS z danymi PNG i wymagany rozmiar w pikselach (Apple: „Icon Composer” / `iconutil`).
 * Warianty @2x mają osobne kody typów.
 */
export const ICNS_TYPES = {
  icp4: 16,
  icp5: 32,
  ic11: 32,
  icp6: 64,
  ic12: 64,
  ic07: 128,
  ic08: 256,
  ic13: 256,
  ic09: 512,
  ic14: 512,
  ic10: 1024,
} as const;

export type IcnsType = keyof typeof ICNS_TYPES;

/** Plik ICNS: nagłówek `icns` + długość całości, potem bloki (typ 4 B, długość 4 B z nagłówkiem bloku, dane). */
export function encodeIcns(entries: ReadonlyArray<{ type: IcnsType; png: Buffer }>): Buffer {
  if (entries.length === 0) throw new Error('ICNS wymaga co najmniej jednego obrazu');
  const blocks = entries.map(({ type, png }) => {
    const { width, height } = pngSize(png);
    const expected = ICNS_TYPES[type];
    if (width !== expected || height !== expected) {
      throw new Error(`Typ ${type} wymaga ${expected}×${expected}, otrzymano ${width}×${height}`);
    }
    const header = Buffer.alloc(8);
    header.write(type, 0, 'ascii');
    header.writeUInt32BE(png.length + 8, 4);
    return Buffer.concat([header, png]);
  });
  const body = Buffer.concat(blocks);
  const header = Buffer.alloc(8);
  header.write('icns', 0, 'ascii');
  header.writeUInt32BE(body.length + 8, 4);
  return Buffer.concat([header, body]);
}
