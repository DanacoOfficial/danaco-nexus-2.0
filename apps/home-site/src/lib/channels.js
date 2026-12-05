// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/channels.js
// Responsibility:   Implements channels.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import site from "../data/site.json" with { type: "json" };
import sitemap from "../data/sitemap.json" with { type: "json" };
import { SITE_URL, urls } from "./stage.js";
import { absoluteUrl } from "./urls.js";
import { entryPath, freeApps, premiumServices } from "./products.js";
import { allItems, helpCategories, isIndexable } from "./content.js";
import { problemTypes } from "./problems.js";

const escapeXml = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const dynamicPages = () => [
  ...freeApps.map((app) => ({ path: `/apps/${app.id}`, priority: "0.8", changeFrequency: "monthly", previous: [] })),
  ...premiumServices.map((service) => ({ path: entryPath(service), priority: "0.8", changeFrequency: "monthly", previous: sitemap.previousPaths[entryPath(service)] ?? [] })),
  ...helpCategories().map((category) => ({ path: category.path, priority: "0.7", changeFrequency: "weekly", previous: [] })),
  ...allItems().map((entry) => ({ path: entry.path, priority: "0.7", changeFrequency: "monthly", lastmod: entry.updatedAt, previous: entry.formerUrls, sitemap: isIndexable(entry) })),
  ...problemTypes().map((problem) => ({ path: problem.path, priority: "0.2", changeFrequency: "yearly", previous: [], sitemap: false })),
];

/** Funkcja zwraca strony mapy witryny: strony stałe z sitemap.json, strony aplikacji z products.json i strony treści;
bez stron z noindex. */
export const sitemapEntries = () => [...sitemap.pages, ...dynamicPages()].filter((page) => page.sitemap !== false);

/** Funkcja zwraca adresy witryny i ich dawne odpowiedniki (wejście generatora przekierowań 301): także strony poza
mapą witryny i kanały. */
export const addressEntries = () => [
  ...sitemap.pages.map((page) => ({ address: page.path, previous: sitemap.previousPaths[page.path] ?? [] })),
  ...dynamicPages().map((page) => ({ address: page.path, previous: page.previous })),
];

export function sitemapXml() {
  const rows = sitemapEntries().map(
    (page) => `<url><loc>${escapeXml(absoluteUrl(page.path))}</loc><changefreq>${page.changeFrequency}</changefreq><priority>${page.priority}</priority>${page.lastmod ? `<lastmod>${escapeXml(page.lastmod)}</lastmod>` : ""}</url>`,
  );
  return ['<?xml version="1.0" encoding="utf-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">', ...rows, "</urlset>", ""].join("\n");
}

/**
 * Funkcja zwraca robots.txt: robot z grupą imienną ignoruje grupę "*", więc każda grupa imienna dostaje pełny zestaw Disallow.
 * Budowa przedsionka (indexable: false) zamyka całą witrynę.
 */
export function robotsTxt() {
  if (!urls.indexable) return ["User-agent: *", "Disallow: /", ""].join("\n");
  const { blocked = [], namedGroups = [] } = site.robots;
  const closed = ["Allow: /", ...site.closedPaths.map((path) => `Disallow: ${path}`)];
  return [
    "User-agent: *",
    ...closed,
    "",
    ...namedGroups.flatMap((robot) => [`User-agent: ${robot}`, ...closed, ""]),
    ...blocked.flatMap((robot) => [`User-agent: ${robot}`, "Disallow: /", ""]),
    `Sitemap: ${SITE_URL}/sitemap.xml`,
    "",
  ].join("\n");
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
