// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/media.mjs
// Responsibility:   Implements media.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { join } from "node:path";
import { exceedances, sum } from "../home-site-media/manifest.mjs";
import { readUsedMedia } from "../home-site-media/used.mjs";
import { finish, option, root } from "./shared.mjs";

/** Pliki mediów użyte na stronach: wpis w manifeście, limity rozmiaru mediów i (gdy katalog mediów jest dostępny) zgodne sumy. */
const mediaRoot = option("media", process.env.DANACO_NEXUS_2_MEDIA_DIR ?? join(root, "apps/home-site/inputs/media"));
const { files, manifest } = readUsedMedia(root);
const bySha = new Map(manifest.files.map((entry) => [entry.path, entry]));
const errors = [];

for (const file of files) if (!bySha.has(file)) errors.push(`plik ${file} nie ma wpisu w manifeście`);
for (const exceeded of exceedances(files.filter((file) => bySha.has(file)).map((file) => bySha.get(file)))) {
  errors.push(`${exceeded.path}: ${exceeded.kind} ${exceeded.size} B > ${exceeded.limit} B`);
}
let verified = 0;
if (existsSync(mediaRoot)) {
  for (const file of files.filter((candidate) => bySha.has(candidate))) {
    try {
      if ((await sum(join(mediaRoot, file))) !== bySha.get(file).sha256) errors.push(`suma pliku ${file} różna od manifestu`);
      else verified += 1;
    } catch {
      errors.push(`brak pliku mediów ${file}`);
    }
  }
}
finish("media", errors, `${files.length} użytych plików mediów w manifeście i w limitach rozmiaru mediów, sumy sprawdzone dla ${verified}`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
