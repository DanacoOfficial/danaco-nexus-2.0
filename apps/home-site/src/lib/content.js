// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/content.js
// Responsibility:   Implements content.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Treści centrum pomocy z eksportu `version: 2` (inputs/content.json): pomoc, wiedza, blog i strony.
//
// Plik wskazuje zmienna CONTENT_FILE; domyślnie inputs/content.json w katalogu budowy (apps/home-site) (zapisuje go potok albo
// tools/home-site-content/prepare-inputs.mjs). Plik niezgodny ze schematem zatrzymuje budowę.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import Ajv2020 from "ajv/dist/2020.js";
import schema from "../data/content.schema.json" with { type: "json" };
import { freeApps, home } from "./products.js";
import categoryData from "../data/help-categories.json" with { type: "json" };
import { localizeOwnUrls, plainText, renderMarkdown } from "./content-markdown.js";

export const KINDS = {
  pomoc: { path: "/help", name: "Pomoc", itemName: "Artykuł", description: "Instrukcje i odpowiedzi na pytania o konto, aplikacje i usługi Nexus." },
  knowledge: { path: "/wiedza", name: "Centrum wiedzy", itemName: "Poradnik", description: "Poradniki: jak zlecać Nexusowi zadania, żeby wynik był od razu dobry." },
  blog: { path: "/blog", name: "Blog", itemName: "Wpis", description: "Nowości, wydania i zmiany w Nexusie." },
  page: { path: "/pages", name: "Strony", itemName: "Strona", description: "" },
};

const CONTENT_PATH = process.env.CONTENT_FILE ?? resolve(process.cwd(), "inputs/content.json");

/** Adres strony pozycji według rodzaju (architektura witryny, rozdział „Mapa stron”). */
export const itemPath = (kind, app, slug) => (kind === "pomoc" ? `/help/${app}/${slug}` : `${KINDS[kind].path}/${slug}`);

function loadItems() {
  const validate = new Ajv2020({ allErrors: true, strict: true }).compile(schema);
  const data = JSON.parse(readFileSync(CONTENT_PATH, "utf8"));
  if (!validate(data)) {
    const details = validate.errors.map((error) => `${error.instancePath || "/"} ${error.message}`).join("; ");
    throw new Error(`Eksport treści niezgodny ze schematem (${CONTENT_PATH}): ${details}`);
  }
  const seen = new Set();
  return data.items.map((entry) => {
    const path = itemPath(entry.kind, entry.app, entry.slug);
    if (seen.has(path)) throw new Error(`Powtórzony adres pozycji treści: ${path}`);
    seen.add(path);
    const body = localizeOwnUrls(entry.body_md);
    const { html, headings } = renderMarkdown(body);
    const text = plainText(body);
    return {
      id: entry.id,
      kind: entry.kind,
      app: entry.app,
      slug: entry.slug,
      path,
      title: entry.title,
      excerpt: entry.excerpt || text.slice(0, 200),
      author: entry.author ?? "",
      tags: entry.tags,
      seo: entry.seo,
      publishedAt: entry.published_at,
      updatedAt: entry.updated_at,
      related: entry.related,
      formerUrls: entry.former_urls,
      html,
      headings,
      text,
      words: text ? text.split(" ").length : 0,
    };
  });
}

let cache;
/** Funkcja zwraca wszystkie pozycje w kolejności eksportu (wczytane raz na budowę). */
export const allItems = () => (cache ??= loadItems());
export const itemsOfKind = (kind) => allItems().filter((entry) => entry.kind === kind);

/** Funkcja zwraca najnowsze pozycje rodzaju według daty publikacji. */
export const newestItems = (kind, count) => [...itemsOfKind(kind)].sort((a, b) => b.publishedAt.localeCompare(a.publishedAt)).slice(0, count);

/** Pozycja nie trafia do mapy witryny, gdy redakcja ustawiła noindex. */
export const isIndexable = (entry) => !entry.seo.noindex;

/**
 * Funkcja zwraca kategorie pomocy: aplikacje z rejestru i kategorie dodatkowe (konto, płatności, usługi Premium).
 * Strona kategorii powstaje tylko dla kategorii, która ma artykuły.
 */
export function helpCategories() {
  const known = [
    { id: home.id, name: home.name },
    ...freeApps.map((entry) => ({ id: entry.id, name: entry.name })),
    ...categoryData.extra,
  ];
  const articles = itemsOfKind("pomoc");
  const unknown = [...new Set(articles.map((entry) => entry.app))].filter((id) => !known.some((category) => category.id === id));
  if (unknown.length) throw new Error(`Artykuły pomocy z nieznaną aplikacją: ${unknown.join(", ")}`);
  return known.map((category) => ({ ...category, path: `/help/${category.id}`, articles: articles.filter((entry) => entry.app === category.id) })).filter((category) => category.articles.length > 0);
}

const MONTHS = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"];
const warsawDate = (iso) => new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Warsaw", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date(iso));

/** Funkcja zwraca datę po polsku, na przykład 24 września 2026 (strefa Europe/Warsaw). */
export function formatDate(iso) {
  const [year, month, day] = warsawDate(iso).split("-");
  return `${Number(day)} ${MONTHS[Number(month) - 1]} ${year}`;
}

/** Data w formacie atrybutu datetime (RRRR-MM-DD, strefa Europe/Warsaw). */
export const machineDate = warsawDate;

/** Funkcja zwraca szacowany czas czytania w minutach (200 słów na minutę, co najmniej 1). */
export const readingMinutes = (entry) => Math.max(1, Math.round(entry.words / 200));

/** Funkcja zwraca liczbę artykułów z poprawną odmianą: 1 artykuł, 2 artykuły, 5 artykułów. */
export function articleCount(count) {
  const last = count % 10;
  const form = count === 1 ? "artykuł" : last >= 2 && last <= 4 && (count % 100 < 12 || count % 100 > 14) ? "artykuły" : "artykułów";
  return `${count} ${form}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
