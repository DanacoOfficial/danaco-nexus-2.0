// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/free-without-ai.mjs
// Responsibility:   Implements free-without-ai.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { collectStrings, distDirectory, finish, isCustomerText, productsPath, readJson } from "./shared.mjs";
import { loadPages, visibleText } from "./html.mjs";

const LETTER = "\\p{L}";
const FORBIDDEN_WORDS = [
  "AI",
  "asystent[\\p{L}]*",
  "agent[\\p{L}]*",
  "model[\\p{L}]*\\s+językow[\\p{L}]*",
  "sztuczn[\\p{L}]*\\s+inteligencj[\\p{L}]*",
];
const PATTERN = new RegExp(`(?<!${LETTER})(?:${FORBIDDEN_WORDS.join("|")})(?!${LETTER})`, "giu");
const FREE_PAGES = (path) => path === "/" || path === "/nexus-home" || path.startsWith("/apps");

/** Fragmenty premium (odpowiednik elementów `[data-premium]`) mogą nazywać Agenta Nexus. */
const isPremiumPath = (path) =>
  /(^|\.)premiumPoints(\[|$|\.)/.test(path) || path === "pages.main.premium" || path.startsWith("pages.main.premium.") || path.startsWith("premium");

const errors = collectStrings(readJson(productsPath), "", isPremiumPath)
  .filter(({ path }) => isCustomerText(path))
  .flatMap(({ path, text }) => [...text.matchAll(PATTERN)].map((match) => `„${match[0]}” w ${path}`));

const dist = distDirectory();
const pages = existsSync(dist) ? loadPages(dist).filter((page) => FREE_PAGES(page.path)) : [];
for (const page of pages) {
  for (const match of visibleText(page.root, { skipPremium: true }).matchAll(PATTERN)) errors.push(`„${match[0]}” na stronie ${page.path} poza elementem premium`);
}
finish("free-without-ai", errors, `0 wystąpień zakazanych słów poza elementami premium (treść i ${pages.length} stron HTML)`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
