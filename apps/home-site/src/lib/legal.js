// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/legal.js
// Responsibility:   Implements legal.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import content from "../data/legal-content.json" with { type: "json" };
import sitemap from "../data/sitemap.json" with { type: "json" };

/** Funkcja zwraca dokument prawny o danym identyfikatorze (privacy, terms, cookies). */
export function findDocument(id) {
  const document = content.documents.find((entry) => entry.document === id);
  if (!document) throw new Error(`Brak dokumentu prawnego: ${id}`);
  return document;
}

export const legalLinks = sitemap.legal;

/** Funkcja zwraca datę w zapisie „28 września 2026”. */
export const formatDate = (isoDate) => new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(`${isoDate}T00:00:00Z`));

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
