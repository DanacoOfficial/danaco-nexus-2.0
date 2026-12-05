#!/usr/bin/env node
// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-downloads/check-downloads.mjs
// Responsibility:   Implements check-downloads.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Kontrole pobierania: schemat-danych (domyślnie) oraz odnosniki-zewnetrzne (--urls: każdy adres odpowiada HTTP 200).
// Użycie: check-downloads.mjs [plik] [--urls] [--exceptions=plik.json]
import { readFile } from "node:fs/promises";
import { validateDownloads, checkUrls } from "./downloads.mjs";

const args = process.argv.slice(2);
const flags = args.filter((a) => a.startsWith("--"));
const file = args.find((a) => !a.startsWith("--")) ?? "apps/home-site/inputs/downloads.json";
const exceptionsFile = flags.find((f) => f.startsWith("--exceptions="))?.slice("--exceptions=".length);
const entries = JSON.parse(await readFile(file, "utf8"));
const errors = await validateDownloads(entries);

if (!errors.length && flags.includes("--urls")) {
  const exceptions = exceptionsFile ? JSON.parse(await readFile(exceptionsFile, "utf8")) : [];
  errors.push(...(await checkUrls(entries.map((entry) => entry.address), exceptions)));
}

if (errors.length) {
  console.error(errors.join("\n"));
  process.exit(1);
}
console.log(`Pobieranie: ${entries.length} pozycji zgodnych${flags.includes("--urls") ? ", adresy odpowiadają HTTP 200" : ""}.`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
