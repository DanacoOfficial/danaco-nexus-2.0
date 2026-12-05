// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/routes.mjs
// Responsibility:   Implements routes.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, readJson, root } from "./shared.mjs";
import { listFiles, pagePath } from "./html.mjs";

const REQUIRED_IDS = ["home", "mail", "one", "cloud", "photos", "calendar", "contacts", "password", "wallet", "chat", "search", "agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"];
const SOURCES = [join(root, "contracts/schemas/home-site/reserved-routes.json"), join(inputsDirectory, "reserved-routes.json")];

function matches(route, urlPath) {
  const base = route.path.replace(/\/$/, "");
  if (route.match === "exact") return urlPath === route.path;
  if (route.match === "prefix") return urlPath.startsWith(route.path);
  return urlPath === base || urlPath.startsWith(`${base}/`);
}

/** Adres URL pliku wariantu: strony bez rozszerzenia .html, pozostałe pliki bez zmian. */
const urlOf = (file) => (file.endsWith(".html") ? pagePath(file) : `/${file}`);

const routes = SOURCES.filter(existsSync).flatMap((path) => readJson(path).routes);
const errors = [];
for (const id of REQUIRED_IDS) {
  if (!routes.some((route) => route.path === `/${id}` || (route.path === "/home" && id === "home"))) errors.push(`brak wiersza dla identyfikatora ${id} w liście tras zarezerwowanych`);
}
const variants = ["production", "staging"].map((stage) => join(distDirectory(), "..", `site-${stage}`)).filter(existsSync);
for (const directory of variants.length ? variants : [distDirectory()]) {
  for (const file of listFiles(directory)) {
    const route = routes.find((candidate) => matches(candidate, urlOf(file)));
    if (route) errors.push(`${directory.split("/").pop()}: plik ${file} leży pod trasą zarezerwowaną ${route.path} (${route.owner})`);
  }
}
finish("reserved-routes", errors, `${routes.length} tras zarezerwowanych, 0 plików pod nimi w ${variants.length || 1} wariantach`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
