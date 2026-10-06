import site from "../data/site.json" with { type: "json" };
import sitemap from "../data/sitemap.json" with { type: "json" };
import { SITE_URL, urls } from "./stage.js";
import { absoluteUrl } from "./urls.js";
import { freeApps } from "./products.js";

const escapeXml = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** Strony mapy witryny: strony stałe z sitemap.json i strony aplikacji z produkty.json. */
export const sitemapEntries = () => [
  ...sitemap.pages,
  ...freeApps.map((app) => ({ path: `/aplikacje/${app.id}`, priority: "0.8", changeFrequency: "monthly" })),
];

export function sitemapXml() {
  const rows = sitemapEntries().map(
    (page) => `<url><loc>${escapeXml(absoluteUrl(page.path))}</loc><changefreq>${page.changeFrequency}</changefreq><priority>${page.priority}</priority></url>`,
  );
  return ['<?xml version="1.0" encoding="utf-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">', ...rows, "</urlset>", ""].join("\n");
}

/**
 * robots.txt: robot z grupą imienną ignoruje grupę "*", więc każda grupa imienna dostaje pełny zestaw Disallow.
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
