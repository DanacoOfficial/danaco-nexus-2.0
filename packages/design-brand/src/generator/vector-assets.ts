// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/vector-assets.ts
// Responsibility:   Implements vector-assets.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Mark } from "../marks/types.js";
import { bimiSvg } from "../render/bimi.js";
import { lockupSvg } from "../render/lockup.js";
import { colorSymbolSvg, monoSymbolSvg, smallSymbolSvg } from "../render/symbol.js";
import { vector } from "./types.js";
import type { Asset } from "./types.js";

export const ICONS_DIRECTORY = "icons/app";
export const BIMI_MARK_ID = "mail";

export const assetDirectory = (mark: Mark): string => `assets/${mark.id}`;

/** Zasoby wektorowe znaku: wchodzą do paczki npm. */
export function vectorAssets(mark: Mark): Asset[] {
  const directory = assetDirectory(mark);
  const symbol = colorSymbolSvg(mark);
  const assets = [
    vector(`${directory}/symbol.svg`, symbol),
    vector(`${directory}/symbol-16.svg`, smallSymbolSvg(mark)),
    vector(`${directory}/symbol-mono.svg`, monoSymbolSvg(mark)),
    vector(`${directory}/lockup-light.svg`, lockupSvg(mark, "light")),
    vector(`${directory}/lockup-dark.svg`, lockupSvg(mark, "dark")),
    vector(`${directory}/favicon.svg`, smallSymbolSvg(mark)),
  ];
  if (mark.inRegistry) {
    assets.push(vector(`${ICONS_DIRECTORY}/${mark.id}.svg`, symbol));
  }
  if (mark.id === BIMI_MARK_ID) {
    assets.push(vector(`${directory}/bimi.svg`, bimiSvg(mark)));
  }
  return assets;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
