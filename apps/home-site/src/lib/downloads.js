// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/downloads.js
// Responsibility:   Implements downloads.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { PLATFORM_LABELS, findEntry } from "./products.js";

const PLATFORM_ORDER = Object.keys(PLATFORM_LABELS);
const sizeFormat = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 1 });

/** Plik manifestu pobierania zapisany przez tools/home-site-downloads/fetch-downloads.mjs; budowa startuje w apps/home-site. */
const manifestPath = () => join(process.env.DANACO_NEXUS_2_WEBSITE_INPUTS ?? join(process.cwd(), "inputs"), "downloads.json");

/** Funkcja zwraca rozmiar pliku w jednostkach dziesiętnych, z przecinkiem dziesiętnym. */
export function formatSize(bytes) {
  if (bytes >= 1e9) return `${sizeFormat.format(bytes / 1e9)} GB`;
  if (bytes >= 1e6) return `${sizeFormat.format(bytes / 1e6)} MB`;
  return `${sizeFormat.format(bytes / 1e3)} KB`;
}

/** Funkcja zwraca pozycje manifestu uzupełnione o nazwy aplikacji i platform, w stałej kolejności; bez manifestu
zwraca pustą listę. */
export function loadDownloads(path = manifestPath()) {
  if (!existsSync(path)) return [];
  return JSON.parse(readFileSync(path, "utf8"))
    .map((item) => {
      const app = findEntry(item.app);
      if (!app) throw new Error(`Manifest pobierania wskazuje nieznaną aplikację: ${item.app}`);
      return { ...item, appName: app.name, platformLabel: PLATFORM_LABELS[item.platform] ?? item.platform, sizeLabel: formatSize(item.size) };
    })
    .sort((a, b) => a.appName.localeCompare(b.appName, "pl") || PLATFORM_ORDER.indexOf(a.platform) - PLATFORM_ORDER.indexOf(b.platform));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
