// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/raster/ico.ts
// Responsibility:   Implements ico.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { pngSize } from "./png.js";

const MAX_ICO_SIZE = 256;
const HEADER_SIZE = 6;
const ENTRY_SIZE = 16;
const BITS_PER_PIXEL = 32;

/** Funkcja koduje plik ICO z obrazami PNG: nagłówek ICONDIR, wpisy ICONDIRENTRY, dane. Rozmiar 256 zapisuje się jako 0. */
export function encodeIco(images: readonly Buffer[]): Buffer {
  if (images.length === 0) {
    throw new Error("ICO wymaga co najmniej jednego obrazu");
  }
  const header = Buffer.alloc(HEADER_SIZE);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(images.length, 4);
  const entries: Buffer[] = [];
  let offset = HEADER_SIZE + ENTRY_SIZE * images.length;
  for (const image of images) {
    const { width, height } = pngSize(image);
    if (width > MAX_ICO_SIZE || height > MAX_ICO_SIZE) {
      throw new Error(`Obraz ICO ${String(width)}x${String(height)} przekracza 256 px`);
    }
    const entry = Buffer.alloc(ENTRY_SIZE);
    entry.writeUInt8(width === MAX_ICO_SIZE ? 0 : width, 0);
    entry.writeUInt8(height === MAX_ICO_SIZE ? 0 : height, 1);
    entry.writeUInt16LE(1, 4);
    entry.writeUInt16LE(BITS_PER_PIXEL, 6);
    entry.writeUInt32LE(image.length, 8);
    entry.writeUInt32LE(offset, 12);
    entries.push(entry);
    offset += image.length;
  }
  return Buffer.concat([header, ...entries, ...images]);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
