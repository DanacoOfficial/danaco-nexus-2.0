// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/shared.mjs
// Responsibility:   Implements shared.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

/** Korzeń repozytorium; testy wskazują katalog z danymi próbnymi zmienną DANACO_NEXUS_2_WEBSITE_ROOT. */
export const root = process.env.DANACO_NEXUS_2_WEBSITE_ROOT ?? join(dirname(fileURLToPath(import.meta.url)), "..", "..");

export const productsPath = join(root, "apps/home-site/src/data/products.json");
export const legalContentPath = join(root, "apps/home-site/src/data/legal-content.json");
export const schemaPath = join(root, "apps/home-site/src/data/products.schema.json");
export const agentToolsPath = join(root, "apps/home-site/src/data/agent-tools.json");
export const agentToolsSchemaPath = join(root, "apps/home-site/src/data/agent-tools.schema.json");
export const inputsDirectory = join(root, "apps/home-site/inputs");
export const appRegistryPath = join(inputsDirectory, "app-registry.json");

export function readJson(path) {
  return JSON.parse(readFileSync(path, "utf8"));
}

/** Wartość opcji wiersza poleceń `--name value`; bez opcji zwraca `fallback`. */
export function option(name, fallback) {
  const index = process.argv.indexOf(`--${name}`);
  return index > 0 && process.argv[index + 1] ? process.argv[index + 1] : fallback;
}

/** Katalog zbudowanego wariantu witryny (`--dist`), domyślnie wariant produkcyjny. */
export const distDirectory = () => resolve(option("dist", join(root, "apps/home-site/dist/site-production")));

/** Wypisuje błędy kontroli i kończy proces kodem 1, a przy braku błędów wypisuje podsumowanie. */
export function finish(name, errors, summary) {
  if (errors.length) {
    errors.forEach((error) => console.error(`${name}: ${error}`));
    console.error(`${name}: ${errors.length} błędów`);
    process.exit(1);
  }
  console.log(`${name}: ${summary}`);
}

const joinPath = (path, key) => (path ? `${path}.${key}` : key);

/** Wszystkie napisy z drzewa JSON jako pary (path, text) z pominięciem gałęzi, dla których `skip(path)` jest prawdziwe. */
export function collectStrings(node, path = "", skip = () => false, result = []) {
  if (skip(path)) return result;
  if (typeof node === "string") {
    result.push({ path, text: node });
  } else if (Array.isArray(node)) {
    node.forEach((item, index) => collectStrings(item, `${path}[${index}]`, skip, result));
  } else if (node && typeof node === "object") {
    for (const [key, value] of Object.entries(node)) {
      collectStrings(value, joinPath(path, key), skip, result);
    }
  }
  return result;
}

/** Pola techniczne (identyfikatory, kody, nazwy plików, ikony), które nie są tekstem dla klienta. */
const TECHNICAL_FIELDS = new Set(["id", "kind", "area", "code", "icon", "availability", "app", "agent", "file", "poster", "ogImage", "freeLimits", "platforms", "section"]);

export function isCustomerText(path) {
  const last = path.replace(/\[\d+\]/g, "").split(".").pop();
  return !TECHNICAL_FIELDS.has(last);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
