// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           deploy/home/build-home-site.mjs
// Responsibility:   Implements build-home-site.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const webDirectory = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "apps", "home-site");
const STAGES = ["production", "staging"];

function buildStage(stage) {
  const result = spawnSync("pnpm", ["exec", "astro", "build"], { cwd: webDirectory, stdio: "inherit", env: { ...process.env, SITE_STAGE: stage, ASTRO_TELEMETRY_DISABLED: "1" } });
  if (result.status !== 0) throw new Error(`Budowa wariantu ${stage} zakończona kodem ${result.status}`);
}

/** Adresy witryny i ich dawne odpowiedniki: wejście generatora przekierowań 301 (jedna mapa 301 w migracji). */
async function writeSiteUrls() {
  process.env.SITE_STAGE = "production";
  process.chdir(webDirectory);
  const { addressEntries } = await import("../../apps/home-site/src/lib/channels.js");
  mkdirSync(join(webDirectory, "dist"), { recursive: true });
  writeFileSync(join(webDirectory, "dist", "site-urls.json"), `${JSON.stringify({ addresses: addressEntries() }, null, 2)}\n`);
}

function publishMedia() {
  const result = spawnSync("node", [join(webDirectory, "..", "..", "tools", "home-site-media", "publish.mjs")], { stdio: "inherit" });
  if (result.status !== 0) throw new Error(`Publikacja mediów zakończona kodem ${result.status}`);
}

publishMedia();
for (const stage of STAGES) buildStage(stage);
await writeSiteUrls();
console.log(`build-both: zbudowano ${STAGES.join(" i ")}`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
