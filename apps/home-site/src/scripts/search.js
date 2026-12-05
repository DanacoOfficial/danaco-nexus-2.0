// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/scripts/search.js
// Responsibility:   Implements search.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const INDEX_URL = "/help/search-index.json";
const FIELD_WEIGHTS = { title: 8, tags: 4, excerpt: 3, body: 1 };
const MAX_RESULTS = 20;

/** Małe litery bez znaków diakrytycznych, żeby „zazolc” znajdowało „zażółć”. */
const normalize = (text) => text.toLocaleLowerCase("pl").replace(/ł/g, "l").normalize("NFD").replace(/[̀-ͯ]/g, "");
const tokens = (query) => normalize(query).split(/[^a-z0-9]+/).filter(Boolean);

/** Funkcja zwraca pozycje zawierające każde słowo zapytania, najlepiej dopasowane pierwsze. */
export function search(index, query) {
  const words = tokens(query);
  if (words.length === 0) return [];
  const results = [];
  for (const entry of index) {
    const fields = Object.fromEntries(Object.keys(FIELD_WEIGHTS).map((field) => [field, normalize(entry[field])]));
    let score = 0;
    const matchesAll = words.every((word) => {
      const found = Object.entries(FIELD_WEIGHTS).filter(([field]) => fields[field].includes(word));
      score += found.reduce((sum, [, weight]) => sum + weight, 0);
      return found.length > 0;
    });
    if (matchesAll) results.push({ entry, score: score + (fields.title.includes(normalize(query).trim()) ? 20 : 0) });
  }
  return results.sort((a, b) => b.score - a.score).slice(0, MAX_RESULTS).map((result) => result.entry);
}

function renderResults(list, status, entries, query) {
  list.replaceChildren(...entries.map((entry) => {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.className = "entry";
    link.href = entry.path;
    const title = document.createElement("h2");
    title.textContent = entry.title;
    const excerpt = document.createElement("p");
    excerpt.textContent = entry.excerpt;
    const meta = document.createElement("p");
    meta.className = "entry__meta";
    meta.textContent = entry.app ? `${entry.kind} · ${entry.app}` : entry.kind;
    link.append(title, excerpt, meta);
    item.append(link);
    return item;
  }));
  if (!query.trim()) status.textContent = "Wpisz słowo albo frazę, żeby przeszukać pomoc, centrum wiedzy i blog.";
  else if (entries.length === 0) status.textContent = `Brak wyników dla „${query.trim()}”. Spróbuj innego słowa albo napisz do nas na stronie kontaktu.`;
  else status.textContent = `Wyniki dla „${query.trim()}”: ${entries.length}`;
}

async function init() {
  const form = document.querySelector("[data-search-form]");
  const list = document.getElementById("search-results");
  const status = document.getElementById("search-status");
  if (!form || !list || !status) return;
  const input = form.querySelector("input[name=q]");
  let index;
  try {
    const response = await fetch(INDEX_URL);
    if (!response.ok) throw new Error(String(response.status));
    index = await response.json();
  } catch (error) {
    console.warn("Nie udało się wczytać indeksu wyszukiwarki", error.message);
    status.textContent = "Nie udało się wczytać wyszukiwarki. Odśwież stronę albo wróć do spisu pomocy.";
    return;
  }
  const run = () => {
    renderResults(list, status, search(index, input.value), input.value);
    const url = new URL(location.href);
    if (input.value.trim()) url.searchParams.set("q", input.value.trim()); else url.searchParams.delete("q");
    history.replaceState(null, "", url);
  };
  form.addEventListener("submit", (event) => { event.preventDefault(); run(); });
  input.addEventListener("input", run);
  input.value = new URLSearchParams(location.search).get("q") ?? "";
  run();
}

if (typeof document !== "undefined") init();

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
