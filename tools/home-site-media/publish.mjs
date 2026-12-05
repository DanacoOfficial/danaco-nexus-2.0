// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-media/publish.mjs
// Responsibility:   Implements publish.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { exceedances, sum } from "./manifest.mjs";
import { readUsedMedia } from "./used.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const mediaRoot = process.env.DANACO_NEXUS_2_MEDIA_DIR ?? join(root, "apps/home-site/inputs/media");
const target = join(root, "apps/home-site/public/media");
const require = process.argv.includes("--require");

const { files, manifest } = readUsedMedia(root);
const bySha = new Map(manifest.files.map((entry) => [entry.path, entry]));
const errors = [];

for (const file of files) if (!bySha.has(file)) errors.push(`plik ${file} użyty na stronach nie ma wpisu w manifeście apps/home-site/media-manifest.json`);
for (const exceeded of exceedances(files.filter((file) => bySha.has(file)).map((file) => bySha.get(file)))) {
  errors.push(`${exceeded.path}: ${exceeded.kind} ${exceeded.size} B przekracza limit rozmiaru mediów ${exceeded.limit} B`);
}

if (!existsSync(mediaRoot)) {
  if (require) errors.push(`brak katalogu mediów ${mediaRoot} (ustaw DANACO_NEXUS_2_MEDIA_DIR)`);
  else console.log(`publish-media: brak katalogu mediów ${mediaRoot}; pliki mediów dostarcza krok dostarczania (${files.length} użytych)`);
} else if (!errors.length) {
  rmSync(target, { recursive: true, force: true });
  for (const file of files) {
    const source = join(mediaRoot, file);
    if (!existsSync(source)) {
      errors.push(`brak pliku mediów ${file}`);
      continue;
    }
    if ((await sum(source)) !== bySha.get(file).sha256) {
      errors.push(`suma pliku ${file} różna od manifestu`);
      continue;
    }
    mkdirSync(dirname(join(target, file)), { recursive: true });
    cpSync(source, join(target, file));
  }
  if (!errors.length) console.log(`publish-media: skopiowano ${files.length} plików z sumą zgodną z manifestem`);
}

if (errors.length) {
  errors.forEach((error) => console.error(`publish-media: ${error}`));
  process.exit(1);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
