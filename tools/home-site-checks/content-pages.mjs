// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/content-pages.mjs
// Responsibility:   Implements content-pages.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, readJson } from "./shared.mjs";
import { listFiles } from "./html.mjs";

const KIND_PATHS = { knowledge: "/wiedza", blog: "/blog", page: "/pages" };
const itemFile = (item) => (item.kind === "pomoc" ? `help/${item.app}/${item.slug}.html` : `${KIND_PATHS[item.kind].slice(1)}/${item.slug}.html`);

/**
 * Strony treści (website.md, rozdział „Mapa stron”): każda pozycja eksportu ma stronę w obu wariantach,
 * strona kategorii pomocy powstaje dla każdej aplikacji z artykułami, a liczba stron /problemy/* równa się liczbie typów w katalogu.
 */
const dist = distDirectory();
const variants = [dist, join(dist, "..", "site-staging")].filter(existsSync);
const contentPath = join(inputsDirectory, "content.json");
const problemsPath = join(inputsDirectory, "problems.json");
const errors = [];
let checked = 0;

if (!existsSync(contentPath)) errors.push("brak inputs/content.json: nie ma z czego sprawdzić pokrycia stron");
if (!existsSync(problemsPath)) errors.push("brak inputs/problems.json: nie ma z czego sprawdzić stron problemów");
if (!errors.length) {
  const { items } = readJson(contentPath);
  const { types } = readJson(problemsPath);
  for (const directory of variants) {
    const name = directory.split("/").pop();
    const files = new Set(listFiles(directory));
    for (const item of items) {
      checked += 1;
      if (!files.has(itemFile(item))) errors.push(`${name}: brak strony ${itemFile(item)} dla pozycji ${item.kind}/${item.slug}`);
    }
    for (const app of new Set(items.filter((item) => item.kind === "pomoc").map((item) => item.app))) {
      if (!files.has(`help/${app}.html`)) errors.push(`${name}: brak strony kategorii help/${app}.html`);
    }
    const problemPages = [...files].filter((file) => /^problemy\/[^/]+\.html$/.test(file));
    if (problemPages.length !== types.length) errors.push(`${name}: stron /problemy/* jest ${problemPages.length}, a typów w katalogu ${types.length}`);
    for (const file of ["help.html", "help/search.html", "help/search-index.json", "wiedza.html", "blog.html", "blog/atom.xml", "blog/rss.xml"]) {
      if (!files.has(file)) errors.push(`${name}: brak pliku ${file}`);
    }
  }
}
finish("content-pages", errors, `${checked} pozycji w ${variants.length} wariantach ma strony, liczba stron problemów zgodna z katalogiem`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
