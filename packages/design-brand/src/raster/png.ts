// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/raster/png.ts
// Responsibility:   Implements png.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Resvg } from "@resvg/resvg-js";

const PNG_SIGNATURE = "89504e470d0a1a0a";
const IHDR_WIDTH_OFFSET = 16;
const IHDR_HEIGHT_OFFSET = 20;

/** Rasteryzuje SVG do PNG o zadanej szerokości (czcionki systemowe tylko na żądanie, bo ich ładowanie wydłuża każdy render); wysokość wynika z proporcji `viewBox`. */
export function renderPng(svg: string, width: number, systemFonts = false): Buffer {
  if (!Number.isInteger(width) || width <= 0) {
    throw new Error(`Szerokość PNG musi być dodatnią liczbą całkowitą, otrzymano ${String(width)}`);
  }
  return new Resvg(svg, {
    fitTo: { mode: "width", value: width },
    font: { loadSystemFonts: systemFonts },
  })
    .render()
    .asPng();
}

export function pngSize(png: Buffer): { width: number; height: number } {
  if (png.subarray(0, 8).toString("hex") !== PNG_SIGNATURE) {
    throw new Error("To nie jest plik PNG");
  }
  return {
    width: png.readUInt32BE(IHDR_WIDTH_OFFSET),
    height: png.readUInt32BE(IHDR_HEIGHT_OFFSET),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
