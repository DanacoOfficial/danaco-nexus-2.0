// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-media/used.mjs
// Responsibility:   Implements used.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { readFileSync } from "node:fs";
import { join } from "node:path";
import { usedMediaFiles } from "../../apps/home-site/src/lib/media.js";

/** Pliki mediów, do których odwołują się strony: pozycje (home, Free, Premium) i strona Premium. */
export function collectUsedMedia(products) {
  const entries = [products.home, ...products.apps, ...products.premium.services];
  const media = [...entries.flatMap((entry) => entry.media ?? []), ...(products.premium.page?.media ?? [])];
  return [...new Set(usedMediaFiles(media))].sort();
}

export function readUsedMedia(root) {
  const products = JSON.parse(readFileSync(join(root, "apps/home-site/src/data/products.json"), "utf8"));
  const manifest = JSON.parse(readFileSync(join(root, "apps/home-site/media-manifest.json"), "utf8"));
  return { files: collectUsedMedia(products), manifest };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
