// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/html.mjs
// Responsibility:   Implements html.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { parse } from "node-html-parser";

const SKIPPED_TAGS = new Set(["script", "style", "template", "noscript", "svg"]);

/** Ścieżki plików katalogu (względem niego), rekurencyjnie. */
export function listFiles(directory, base = directory) {
  if (!existsSync(directory)) return [];
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const full = join(directory, entry.name);
    return entry.isDirectory() ? listFiles(full, base) : [relative(base, full)];
  });
}

/** Adres strony z nazwy pliku: index.html to "/", a.html to "/a". */
export function pagePath(file) {
  const path = `/${file.replace(/\.html$/, "")}`.replace(/\/index$/, "");
  return path === "" ? "/" : path;
}

export function loadPages(dist) {
  return listFiles(dist)
    .filter((file) => file.endsWith(".html"))
    .map((file) => ({ file, path: pagePath(file), root: parse(readFileSync(join(dist, file), "utf8")) }));
}

/** Widoczny tekst węzła bez skryptów, stylów i grafiki; `skipPremium` pomija elementy [data-premium]. */
export function visibleText(node, { skipPremium = false } = {}) {
  if (node.nodeType === 3) return node.rawText;
  if (node.nodeType !== 1) return "";
  if (SKIPPED_TAGS.has(node.rawTagName?.toLowerCase())) return "";
  if (skipPremium && node.hasAttribute("data-premium")) return "";
  return node.childNodes.map((child) => visibleText(child, { skipPremium })).join(" ");
}

/** Dane strukturalne strony: sparsowane bloki application/ld+json. */
export function jsonLdBlocks(root) {
  return root.querySelectorAll('script[type="application/ld+json"]').map((script) => JSON.parse(script.text));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
