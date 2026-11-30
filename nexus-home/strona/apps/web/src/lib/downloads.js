// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { PLATFORM_LABELS, findEntry } from "./products.js";

const PLATFORM_ORDER = Object.keys(PLATFORM_LABELS);
const sizeFormat = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 1 });

/** Plik manifestu pobierania zapisany przez tools/fetch-downloads.mjs; budowa startuje w apps/web. */
const manifestPath = () => join(process.env.NEXUS_WEBSITE_INPUTS ?? join(process.cwd(), "inputs"), "downloads.json");

/** Rozmiar pliku w jednostkach dziesiętnych, z przecinkiem dziesiętnym. */
export function formatSize(bytes) {
  if (bytes >= 1e9) return `${sizeFormat.format(bytes / 1e9)} GB`;
  if (bytes >= 1e6) return `${sizeFormat.format(bytes / 1e6)} MB`;
  return `${sizeFormat.format(bytes / 1e3)} KB`;
}

/** Pozycje manifestu uzupełnione o nazwy aplikacji i platform, w stałej kolejności; bez manifestu pusta lista. */
export function loadDownloads(path = manifestPath()) {
  if (!existsSync(path)) return [];
  return JSON.parse(readFileSync(path, "utf8"))
    .map((item) => {
      const app = findEntry(item.aplikacja);
      if (!app) throw new Error(`Manifest pobierania wskazuje nieznaną aplikację: ${item.aplikacja}`);
      return { ...item, appName: app.name, platformLabel: PLATFORM_LABELS[item.platforma] ?? item.platforma, sizeLabel: formatSize(item.rozmiar) };
    })
    .sort((a, b) => a.appName.localeCompare(b.appName, "pl") || PLATFORM_ORDER.indexOf(a.platforma) - PLATFORM_ORDER.indexOf(b.platforma));
}
