// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/plan.ts
// Responsibility:   Implements plan.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { MARKS } from "../marks/index.js";
import type { Mark } from "../marks/types.js";
import { faviconIco, rasterAssets } from "./raster-assets.js";
import type { Asset } from "./types.js";
import { assetDirectory, vectorAssets } from "./vector-assets.js";

export function markAssets(mark: Mark): Asset[] {
  return [
    ...vectorAssets(mark),
    { path: `${assetDirectory(mark)}/favicon.ico`, content: faviconIco(mark), distribution: "npm" },
    ...rasterAssets(mark),
  ];
}

export function allAssets(marks: readonly Mark[] = MARKS): Asset[] {
  return marks.flatMap(markAssets);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
