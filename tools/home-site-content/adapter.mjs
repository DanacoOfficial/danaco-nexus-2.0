// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-content/adapter.mjs
// Responsibility:   Implements adapter.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Adapter eksportu treści: dzisiejszy format `wersja: 1` (portal Nexus AI) na kontrakt `version: 2` z centrum pomocy. */

/** Adres pozycji w portalu sprzed przełączenia, według rodzaju z eksportu wersji 1. */
const LEGACY_PREFIX = { blog: "/portal/blog", knowledge: "/portal/wiedza", documentation: "/portal/dokumentacja", page: "/portal/s" };

/** Rodzaj z eksportu wersji 1 na rodzaj kontraktu wersji 2 i aplikację: dokumentacja portalu dotyczy dziś Nexus AI. */
const KIND_MAP = { blog: ["blog", null], knowledge: ["knowledge", null], documentation: ["help", "ai"], page: ["page", null] };

/** Dawne adresy portalu w treści pozycji na adresy witryny według uzgodnionej listy par (architektura witryny, rozdział „Uzgodniona lista par adresów treści”). */
const LEGACY_PATH_REWRITES = [
  [/\/portal\/dokumentacja\/([a-z0-9-]+)/g, "/help/ai/$1"],
  [/\/portal\/(blog|wiedza)(?![\w-])/g, "/$1"],
  [/\/portal\/dokumentacja(?![\w-])/g, "/help"],
  [/\/portal\/s\/([a-z0-9-]+)/g, "/pages/$1"],
  [/\/portal\/narzedzia(?![\w-])/g, "/premium/agent/tools"],
  [/\/portal\/funkcje(?![\w-])/g, "/premium/ai"],
  [/\/portal\/oferta(?![\w-])/g, "/premium"],
  [/\/portal\/szukaj(?![\w-])/g, "/help/search"],
  [/\/portal\/(cennik|kontakt|prywatnosc|regulamin|cookies)(?![\w-])/g, "/$1"],
];

export const rewriteLegacyPaths = (markdown) => LEGACY_PATH_REWRITES.reduce((text, [pattern, target]) => text.replace(pattern, target), markdown);

function convertSeo(seo = {}) {
  return {
    ...(seo.meta_title ? { title: seo.meta_title } : {}),
    ...(seo.meta_description ? { description: seo.meta_description } : {}),
    ...(seo.og_image ? { og_image: seo.og_image } : {}),
    ...(seo.noindex ? { noindex: true } : {}),
  };
}

function convertDates(entry) {
  return {
    published_at: entry.published_at || entry.created_at,
    updated_at: entry.updated_at || entry.published_at || entry.created_at,
  };
}

function convertEntry(entry, legacyKind, [kind, app]) {
  return {
    id: entry.id,
    kind,
    app,
    slug: entry.slug,
    title: entry.title,
    excerpt: entry.excerpt ?? "",
    body_md: rewriteLegacyPaths(entry.body),
    tags: entry.tags ?? [],
    author: entry.author || null,
    seo: convertSeo(entry.seo),
    ...convertDates(entry),
    related: [],
    former_urls: [`${LEGACY_PREFIX[legacyKind]}/${entry.slug}`],
  };
}

export function convertV1ToV2(exportV1, generatedAt = new Date().toISOString()) {
  if (exportV1.version !== 1) throw new Error(`Adapter przyjmuje eksport wersji 1, otrzymano ${exportV1.version}`);
  const items = [];
  for (const [legacyKind, mapping] of Object.entries(KIND_MAP)) {
    for (const entry of exportV1.kinds?.[legacyKind] ?? []) {
      if (entry.status === "published") items.push(convertEntry(entry, legacyKind, mapping));
    }
  }
  return { version: 2, generated_at: generatedAt, items };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
