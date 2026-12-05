// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/links.mjs
// Responsibility:   Implements links.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parse } from "node-html-parser";
import { distDirectory, finish, readJson, root } from "./shared.mjs";
import { listFiles, loadPages } from "./html.mjs";
import { urls } from "./stage-urls.mjs";

const dist = distDirectory();
const pages = loadPages(dist);
const files = new Set(listFiles(dist));
/** Media leżą poza gitem; ich obecność gwarantuje manifest sum (kontrola media), więc odnośnik do pliku z manifestu jest poprawny. */
const mediaManifestPath = join(root, "apps/home-site/media-manifest.json");
const mediaFiles = new Set(existsSync(mediaManifestPath) ? readJson(mediaManifestPath).files.map((entry) => `media/${entry.path}`) : []);
const siteHost = new URL(urls.site).host;

/** Plik odpowiadający adresowi wewnętrznemu: strona .html, plik statyczny albo katalog z index.html. */
function targetFile(path) {
  const clean = path.replace(/^\//, "");
  if (mediaFiles.has(clean)) return clean;
  return [clean || "index.html", `${clean}.html`, `${clean}/index.html`].find((candidate) => files.has(candidate));
}

function anchorExists(file, fragment) {
  if (!fragment || !file.endsWith(".html")) return true;
  const root = parse(readFileSync(join(dist, file), "utf8"));
  return Boolean(root.querySelector(`[id="${fragment}"], a[name="${fragment}"]`));
}

const errors = [];
let checked = 0;
for (const page of pages) {
  const references = [
    ...page.root.querySelectorAll("a[href]").map((node) => node.getAttribute("href")),
    ...page.root.querySelectorAll("img[src], script[src], source[src]").map((node) => node.getAttribute("src")),
    ...page.root.querySelectorAll("link[href]").filter((node) => !["canonical", "alternate"].includes(node.getAttribute("rel"))).map((node) => node.getAttribute("href")),
  ];
  for (const reference of references) {
    if (/^(mailto:|tel:|data:)/.test(reference)) continue;
    const url = new URL(reference, `https://${siteHost}${page.path === "/" ? "/" : `${page.path}`}`);
    if (url.host !== siteHost) continue;
    checked += 1;
    const file = targetFile(decodeURIComponent(url.pathname));
    if (!file) errors.push(`${page.path}: martwy odnośnik ${reference}`);
    else if (!anchorExists(file, decodeURIComponent(url.hash.slice(1)))) errors.push(`${page.path}: brak kotwicy ${reference}`);
  }
}
const sitemapPath = join(dist, "sitemap.xml");
if (existsSync(sitemapPath)) {
  for (const [, location] of readFileSync(sitemapPath, "utf8").matchAll(/<loc>([^<]+)<\/loc>/g)) {
    if (!targetFile(new URL(location).pathname)) errors.push(`mapa witryny wskazuje nieistniejący adres ${location}`);
  }
} else errors.push("brak sitemap.xml");
finish("links", errors, `${checked} odnośników i zasobów wewnętrznych oraz adresy mapy witryny istnieją`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
