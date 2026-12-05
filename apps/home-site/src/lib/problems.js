// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/problems.js
// Responsibility:   Implements problems.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Strony /problemy/<typ>: katalog typów błędów platformy (inputs/problems.json) z tekstami pomocy.
//
// Teksty `help_title` i `help_action` pochodzą z katalogu platformy, a do czasu ich dopisania tam
// z pliku data/problem-help.json. Typ bez tekstów zatrzymuje budowę.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import overlay from "../data/problem-help.json" with { type: "json" };

const CATALOG_PATH = process.env.PROBLEMS_FILE ?? resolve(process.cwd(), "inputs/problems.json");

function load() {
  const catalog = JSON.parse(readFileSync(CATALOG_PATH, "utf8"));
  if (!Array.isArray(catalog.types) || catalog.types.length === 0) throw new Error(`Katalog problemów bez typów (${CATALOG_PATH})`);
  return catalog.types.map((entry) => {
    const helpTitle = entry.help_title ?? overlay[entry.type]?.help_title;
    const helpAction = entry.help_action ?? overlay[entry.type]?.help_action;
    if (!helpTitle || !helpAction) throw new Error(`Typ problemu ${entry.type} nie ma tekstów pomocy`);
    return { type: entry.type, status: entry.status, title: entry.title, helpTitle, helpAction, path: `/problemy/${entry.type}` };
  });
}

let cache;
/** Funkcja zwraca typy problemów z tekstami pomocy w kolejności katalogu (wczytane raz na budowę). */
export const problemTypes = () => (cache ??= load());

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
