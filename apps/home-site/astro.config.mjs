// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/astro.config.mjs
// Responsibility:   Implements astro.config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { defineConfig } from "astro/config";
import { readFileSync } from "node:fs";

const stage = process.env.SITE_STAGE ?? "production";
const urls = JSON.parse(readFileSync(new URL(`./src/data/urls.${stage}.json`, import.meta.url), "utf8"));

// Pliki podawane bez rozszerzenia i bez ukośnika na końcu: strona /cennik to plik cennik.html (reguła try_files wpisu witryny w rejestrze składników).
export default defineConfig({
  site: urls.site,
  output: "static",
  outDir: `./dist/site-${stage}`,
  trailingSlash: "never",
  build: { format: "file", assets: "_astro", inlineStylesheets: "never" },
  compressHTML: true,
  devToolbar: { enabled: false },
  prefetch: false,
  vite: { build: { assetsInlineLimit: 0 } },
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
