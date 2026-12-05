// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/ios-icons.ts
// Responsibility:   Implements ios-icons.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Mark } from "../marks/types.js";
import { renderPng } from "../raster/png.js";
import { fullBleedSvg } from "../render/variants.js";
import { assetDirectory } from "./vector-assets.js";
import { release } from "./types.js";
import type { Asset } from "./types.js";

interface IconSlot {
  readonly idiom: "iphone" | "ipad" | "ios-marketing";
  readonly points: number;
  readonly scale: 1 | 2 | 3;
}

const SLOTS: readonly IconSlot[] = [
  { idiom: "iphone", points: 20, scale: 2 },
  { idiom: "iphone", points: 20, scale: 3 },
  { idiom: "iphone", points: 29, scale: 2 },
  { idiom: "iphone", points: 29, scale: 3 },
  { idiom: "iphone", points: 40, scale: 2 },
  { idiom: "iphone", points: 40, scale: 3 },
  { idiom: "iphone", points: 60, scale: 2 },
  { idiom: "iphone", points: 60, scale: 3 },
  { idiom: "ipad", points: 20, scale: 1 },
  { idiom: "ipad", points: 20, scale: 2 },
  { idiom: "ipad", points: 29, scale: 1 },
  { idiom: "ipad", points: 29, scale: 2 },
  { idiom: "ipad", points: 40, scale: 1 },
  { idiom: "ipad", points: 40, scale: 2 },
  { idiom: "ipad", points: 76, scale: 1 },
  { idiom: "ipad", points: 76, scale: 2 },
  { idiom: "ipad", points: 83.5, scale: 2 },
  { idiom: "ios-marketing", points: 1024, scale: 1 },
];

const pixels = (slot: IconSlot): number => Math.round(slot.points * slot.scale);

/** Zestaw `AppIcon.appiconset`: pełne pole bez przezroczystości i zaokrągleń (system sam przycina). */
export function iosAssets(mark: Mark): Asset[] {
  const directory = `${assetDirectory(mark)}/ios/AppIcon.appiconset`;
  const svg = fullBleedSvg(mark);
  const sizes = [...new Set(SLOTS.map(pixels))];
  const images = sizes.map((size) =>
    release(`${directory}/icon-${String(size)}.png`, renderPng(svg, size)),
  );
  const contents = {
    images: SLOTS.map((slot) => ({
      idiom: slot.idiom,
      size: `${String(slot.points)}x${String(slot.points)}`,
      scale: `${String(slot.scale)}x`,
      filename: `icon-${String(pixels(slot))}.png`,
    })),
    info: { version: 1, author: "xcode" },
  };
  return [
    ...images,
    release(`${directory}/Contents.json`, `${JSON.stringify(contents, null, 2)}\n`),
  ];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
