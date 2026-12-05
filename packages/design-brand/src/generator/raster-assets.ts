// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/raster-assets.ts
// Responsibility:   Implements raster-assets.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Mark } from "../marks/types.js";
import { encodeIcns, ICNS_TYPES } from "../raster/icns.js";
import type { IcnsType } from "../raster/icns.js";
import { encodeIco } from "../raster/ico.js";
import { renderPng } from "../raster/png.js";
import { colorSymbolSvg, smallSymbolSvg } from "../render/symbol.js";
import {
  MASKABLE_SAFE_RADIUS,
  androidBackgroundSvg,
  androidForegroundSvg,
  androidMonochromeSvg,
  fullBleedSvg,
  macosIconSvg,
} from "../render/variants.js";
import { iosAssets } from "./ios-icons.js";
import { release } from "./types.js";
import type { Asset } from "./types.js";
import { assetDirectory } from "./vector-assets.js";

const SMALL_SYMBOL_MAX_SIZE = 24;
const FAVICON_SIZES = [16, 32, 48];
const WINDOWS_ICON_SIZES = [16, 20, 24, 32, 40, 48, 64, 256];
const PWA_SIZES = [192, 512];
const ANDROID_LAYER_SIZE = 432;
const PLAY_ICON_SIZE = 512;
const APP_STORE_ICON_SIZE = 1024;

export function faviconIco(mark: Mark): Buffer {
  return encodeIco(FAVICON_SIZES.map((size) => renderPng(smallOrFull(mark, size), size)));
}

function smallOrFull(mark: Mark, size: number): string {
  return size <= SMALL_SYMBOL_MAX_SIZE ? smallSymbolSvg(mark) : colorSymbolSvg(mark);
}

function desktopAssets(mark: Mark): Asset[] {
  const directory = assetDirectory(mark);
  const macos = macosIconSvg(mark);
  return [
    release(
      `${directory}/windows/app.ico`,
      encodeIco(WINDOWS_ICON_SIZES.map((size) => renderPng(smallOrFull(mark, size), size))),
    ),
    release(
      `${directory}/macos/AppIcon.icns`,
      encodeIcns(
        (Object.keys(ICNS_TYPES) as IcnsType[]).map((type) => ({
          type,
          png: renderPng(macos, ICNS_TYPES[type]),
        })),
      ),
    ),
  ];
}

function webAndMobileAssets(mark: Mark): Asset[] {
  const directory = assetDirectory(mark);
  const symbol = colorSymbolSvg(mark);
  const layers: readonly [string, string][] = [
    ["background", androidBackgroundSvg(mark)],
    ["foreground", androidForegroundSvg(mark)],
    ["monochrome", androidMonochromeSvg(mark)],
  ];
  return [
    ...PWA_SIZES.map((size) =>
      release(`${directory}/pwa/icon-${String(size)}.png`, renderPng(symbol, size)),
    ),
    release(
      `${directory}/pwa/icon-maskable-512.png`,
      renderPng(fullBleedSvg(mark, MASKABLE_SAFE_RADIUS), 512),
    ),
    ...layers.map(([name, svg]) =>
      release(`${directory}/android/${name}.png`, renderPng(svg, ANDROID_LAYER_SIZE)),
    ),
    release(`${directory}/store/play-icon-512.png`, renderPng(fullBleedSvg(mark), PLAY_ICON_SIZE)),
    release(
      `${directory}/store/app-store-icon-1024.png`,
      renderPng(fullBleedSvg(mark), APP_STORE_ICON_SIZE),
    ),
    ...iosAssets(mark),
  ];
}

/** Funkcja zwraca rastry i kontenery ikon systemowych, które trafiają poza paczkę npm, do katalogu wersji rejestru. */
export function rasterAssets(mark: Mark): Asset[] {
  return [...desktopAssets(mark), ...webAndMobileAssets(mark)];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
