// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/legal.mjs
// Responsibility:   Implements legal.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { join } from "node:path";
import { distDirectory, finish, readJson, root } from "./shared.mjs";
import { loadPages, visibleText } from "./html.mjs";

const seller = readJson(join(root, "apps/home-site/src/data/seller.json"));
const sitemap = readJson(join(root, "apps/home-site/src/data/sitemap.json"));
const legal = readJson(join(root, "apps/home-site/src/data/legal-content.json"));
const ADDRESS_PAGES = new Set(["/contact", ...sitemap.legal.map((entry) => entry.path)]);
const errors = [];
const pages = loadPages(distDirectory());
const byPath = new Map(pages.map((page) => [page.path, page]));

for (const entry of sitemap.legal) {
  const document = legal.documents.find((item) => item.document === entry.document);
  const page = byPath.get(entry.path);
  if (!document) errors.push(`${entry.path}: brak dokumentu ${entry.document} w legal-content.json`);
  else if (!page) errors.push(`${entry.path}: brak strony w wariancie`);
  else {
    const headings = page.root.querySelectorAll(".legal__section h2").map((node) => node.text.trim());
    for (const section of document.content) {
      if (!headings.includes(section.title)) errors.push(`${entry.path}: brak sekcji „${section.title}”`);
    }
    if (!page.root.querySelector("main h1")) errors.push(`${entry.path}: brak nagłówka h1`);
    if (!visibleText(page.root).includes(`Wersja ${document.version}`)) errors.push(`${entry.path}: brak wersji dokumentu na stronie`);
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(document?.effective_from ?? "")) errors.push(`${entry.path}: effective_from nie jest datą RRRR-MM-DD`);
}
for (const page of pages) {
  const hasAddress = visibleText(page.root).includes(seller.street);
  if (hasAddress && !ADDRESS_PAGES.has(page.path)) errors.push(`${page.path}: adres siedziby poza /contact i dokumentami prawnymi`);
  if (!hasAddress && ADDRESS_PAGES.has(page.path)) errors.push(`${page.path}: brak adresu siedziby`);
}
finish("legal", errors, `${sitemap.legal.length} dokumentów prawnych w pełni na stronach, adres siedziby tylko na ${ADDRESS_PAGES.size} stronach`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
