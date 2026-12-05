// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/feeds.js
// Responsibility:   Implements feeds.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Kanały Atom i RSS bloga. Identyfikatory wpisów w wariancie produkcyjnym są takie jak w dzisiejszym portalu
// (adres wpisu pod /portal/blog), żeby czytniki nie pokazały starych wpisów jako nowych; pozycja bez dawnego adresu dostaje urn:uuid.
import { KINDS, newestItems } from "./content.js";
import { SITE_URL } from "./stage.js";
import { absoluteUrl } from "./urls.js";

const FEED_LIMIT = 50;
/** Stała zawiera identyfikator kanału z dzisiejszego portalu; w wariancie produkcyjnym jest równa dawnemu. */
const FEED_ID = `${SITE_URL}/portal/blog`;
const FEED_TITLE = "Nexus: blog";

const escapeXml = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** Funkcja zwraca stabilny identyfikator wpisu: dawny adres w portalu albo urn:uuid z identyfikatora pozycji. */
export const entryId = (entry) => (entry.formerUrls[0] ? `${SITE_URL}${entry.formerUrls[0]}` : `urn:uuid:${entry.id}`);

const feedEntries = () => newestItems("blog", FEED_LIMIT);
const lastUpdated = (entries) => entries.map((entry) => entry.updatedAt).sort().pop() ?? "1970-01-01T00:00:00Z";

export function atomFeed() {
  const entries = feedEntries();
  const rows = [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="pl">',
    `<title>${FEED_TITLE}</title>`,
    `<subtitle>${escapeXml(KINDS.blog.description)}</subtitle>`,
    `<id>${escapeXml(FEED_ID)}</id>`,
    `<link rel="alternate" type="text/html" href="${escapeXml(absoluteUrl("/blog"))}"/>`,
    `<link rel="self" type="application/atom+xml" href="${escapeXml(`${SITE_URL}/blog/atom.xml`)}"/>`,
    `<updated>${lastUpdated(entries)}</updated>`,
    "<author><name>Nexus</name></author>",
  ];
  for (const entry of entries) {
    rows.push(
      "<entry>",
      `<title>${escapeXml(entry.title)}</title>`,
      `<id>${escapeXml(entryId(entry))}</id>`,
      `<link rel="alternate" type="text/html" href="${escapeXml(absoluteUrl(entry.path))}"/>`,
      `<updated>${entry.updatedAt}</updated>`,
      `<published>${entry.publishedAt}</published>`,
      `<summary type="text">${escapeXml(entry.excerpt)}</summary>`,
      ...(entry.author ? [`<author><name>${escapeXml(entry.author)}</name></author>`] : []),
      ...entry.tags.map((tag) => `<category term="${escapeXml(tag)}"/>`),
      "</entry>",
    );
  }
  rows.push("</feed>", "");
  return rows.join("\n");
}

export function rssFeed() {
  const entries = feedEntries();
  const rows = [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
    "<channel>",
    `<title>${FEED_TITLE}</title>`,
    `<link>${escapeXml(absoluteUrl("/blog"))}</link>`,
    `<description>${escapeXml(KINDS.blog.description)}</description>`,
    "<language>pl-PL</language>",
    `<lastBuildDate>${new Date(lastUpdated(entries)).toUTCString()}</lastBuildDate>`,
    `<atom:link href="${escapeXml(`${SITE_URL}/blog/rss.xml`)}" rel="self" type="application/rss+xml"/>`,
  ];
  for (const entry of entries) {
    rows.push(
      "<item>",
      `<title>${escapeXml(entry.title)}</title>`,
      `<link>${escapeXml(absoluteUrl(entry.path))}</link>`,
      `<guid isPermaLink="false">${escapeXml(entryId(entry))}</guid>`,
      `<pubDate>${new Date(entry.publishedAt).toUTCString()}</pubDate>`,
      `<description>${escapeXml(entry.excerpt)}</description>`,
      ...entry.tags.map((tag) => `<category>${escapeXml(tag)}</category>`),
      "</item>",
    );
  }
  rows.push("</channel>", "</rss>", "");
  return rows.join("\n");
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
