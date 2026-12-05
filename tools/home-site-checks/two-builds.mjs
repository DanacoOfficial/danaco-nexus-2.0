// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/two-builds.mjs
// Responsibility:   Implements two-builds.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { readFileSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, readJson, root } from "./shared.mjs";
import { listFiles } from "./html.mjs";

const TEXT_FILE = /\.(html|xml|txt|js|css|json|svg)$/;
// Elementy zależne od pola indexable w urls.<stage>.json: kanoniczny, noindex i robots.txt.
const INDEXING_TAGS = [/<link rel="canonical"[^>]*>/g, /<meta name="robots" content="noindex, follow">/g];

const dist = distDirectory();
const productionDirectory = join(dist, "..", "site-production");
const stagingDirectory = join(dist, "..", "site-staging");
const values = ["production", "staging"].map((stage) => readJson(join(root, `apps/home-site/src/data/urls.${stage}.json`)));
const errors = [];

function normalized(directory, urls, file) {
  let text = readFileSync(join(directory, file), "utf8");
  for (const [key, value] of Object.entries(urls)) if (typeof value === "string" && value.startsWith("https://")) text = text.split(value).join(`{${key}}`);
  for (const pattern of INDEXING_TAGS) text = text.replace(pattern, "");
  return text;
}

const productionFiles = listFiles(productionDirectory);
const stagingFiles = listFiles(stagingDirectory);
for (const file of productionFiles.filter((name) => !stagingFiles.includes(name))) errors.push(`plik ${file} tylko w wariancie produkcyjnym`);
for (const file of stagingFiles.filter((name) => !productionFiles.includes(name))) errors.push(`plik ${file} tylko w wariancie przedsionka`);
for (const file of productionFiles.filter((name) => stagingFiles.includes(name) && TEXT_FILE.test(name) && name !== "robots.txt")) {
  if (normalized(productionDirectory, values[0], file) !== normalized(stagingDirectory, values[1], file)) errors.push(`plik ${file} różni się poza wartościami z urls.<stage>.json`);
}
finish("two-builds", errors, `${productionFiles.length} plików: różnice tylko w adresach z urls.<stage>.json`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
