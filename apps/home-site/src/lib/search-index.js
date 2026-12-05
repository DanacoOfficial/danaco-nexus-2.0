// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
// Indeks wyszukiwarki /pomoc/szukaj: statyczny plik JSON budowany z eksportu treści, przeszukiwany w przeglądarce.
import { KINDS, allItems, helpCategories } from "./content.js";

/** Tekst treści do przeszukiwania: początek treści wystarcza, tytuł, zajawka i znaczniki są osobno. */
const BODY_LIMIT = 6000;

export function searchIndex() {
  const appNames = new Map(helpCategories().map((category) => [category.id, category.name]));
  return allItems()
    .filter((entry) => !entry.seo.noindex)
    .map((entry) => ({
      title: entry.title,
      path: entry.path,
      kind: KINDS[entry.kind].name,
      app: entry.app ? appNames.get(entry.app) ?? "" : "",
      excerpt: entry.excerpt,
      tags: entry.tags.join(" "),
      body: entry.text.slice(0, BODY_LIMIT),
    }));
}
