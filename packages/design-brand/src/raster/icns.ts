// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/raster/icns.ts
// Responsibility:   Implements icns.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { pngSize } from "./png.js";

/** Typy ICNS z danymi PNG i wymagany rozmiar w pikselach; warianty @2x mają osobne kody. */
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

const BLOCK_HEADER_SIZE = 8;

function blockHeader(code: string, length: number): Buffer {
  const header = Buffer.alloc(BLOCK_HEADER_SIZE);
  header.write(code, 0, "ascii");
  header.writeUInt32BE(length, 4);
  return header;
}

/** Funkcja koduje plik ICNS: nagłówek `icns` z długością całości, potem bloki (typ, długość z nagłówkiem, PNG). */
export function encodeIcns(entries: readonly { type: IcnsType; png: Buffer }[]): Buffer {
  if (entries.length === 0) {
    throw new Error("ICNS wymaga co najmniej jednego obrazu");
  }
  const blocks = entries.map(({ type, png }) => {
    const { width, height } = pngSize(png);
    const expected = ICNS_TYPES[type];
    if (width !== expected || height !== expected) {
      throw new Error(
        `Typ ${type} wymaga ${String(expected)}x${String(expected)}, otrzymano ${String(width)}x${String(height)}`,
      );
    }
    return Buffer.concat([blockHeader(type, png.length + BLOCK_HEADER_SIZE), png]);
  });
  const body = Buffer.concat(blocks);
  return Buffer.concat([blockHeader("icns", body.length + BLOCK_HEADER_SIZE), body]);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
