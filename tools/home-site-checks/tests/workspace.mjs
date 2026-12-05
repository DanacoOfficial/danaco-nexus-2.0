// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/tests/workspace.mjs
// Responsibility:   Implements workspace.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";

export const repository = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
const DATA_FILES = ["products.json", "products.schema.json", "agent-tools.json", "agent-tools.schema.json", "sitemap.json", "seller.json", "urls.production.json", "urls.staging.json", "problem-help.json"];

const readData = (name) => JSON.parse(readFileSync(join(repository, "apps/home-site/src/data", name), "utf8"));

export const seller = readData("seller.json");
export const products = () => readData("products.json");

export const FOOTER = `<footer><p>© 2026 ${seller.name} KRS ${seller.krs} NIP ${seller.nip} REGON ${seller.regon}</p></footer>`;

/** Poprawna, minimalna strona HTML; `body` trafia przed stopkę. */
export function page(body = "<h1>Strona</h1><p>Treść strony.</p>", { footer = FOOTER, head = "" } = {}) {
  return `<!doctype html><html lang="pl"><head><meta charset="utf-8"><title>Strona</title>${head}</head><body><main id="content">${body}</main>${footer}</body></html>`;
}

function fileWriter(root) {
  return (relative, content) => {
    mkdirSync(dirname(join(root, relative)), { recursive: true });
    writeFileSync(join(root, relative), typeof content === "string" ? content : JSON.stringify(content));
  };
}

const writeAll = (write, directory, files) => Object.entries(files).forEach(([name, content]) => write(`${directory}${name}`, content));

/** Tymczasowy korzeń repozytorium z danymi witryny i wariantami budowy zapisanymi z `files`. */
export function createWorkspace({ production = {}, staging = null, data = {}, extra = {} } = {}) {
  const root = mkdtempSync(join(tmpdir(), "website-check-"));
  const dataDirectory = join(root, "apps/home-site/src/data");
  mkdirSync(dataDirectory, { recursive: true });
  for (const name of DATA_FILES) cpSync(join(repository, "apps/home-site/src/data", name), join(dataDirectory, name));
  mkdirSync(join(root, "contracts/schemas/home-site"), { recursive: true });
  cpSync(join(repository, "contracts/schemas/home-site/reserved-routes.json"), join(root, "contracts/schemas/home-site/reserved-routes.json"));
  const write = fileWriter(root);
  const distRoot = "apps/home-site/dist";
  const defaults = { "index.html": page(), "sitemap.xml": '<urlset><url><loc>https://danaco-nexus.pl/</loc></url></urlset>' };
  writeAll(write, `${distRoot}/site-production/`, { ...defaults, ...production });
  writeAll(write, `${distRoot}/site-staging/`, staging ?? { ...defaults, ...production });
  writeAll(write, "apps/home-site/src/data/", data);
  writeAll(write, "", extra);
  return { root, dist: join(root, distRoot, "site-production"), write, remove: () => rmSync(root, { recursive: true, force: true }) };
}

/** Uruchamia kontrolę jako proces; zwraca kod wyjścia i połączone wyjścia. */
export function runCheck(script, workspace, args = [], env = {}) {
  const result = spawnSync("node", [join(repository, "tools/home-site-checks", script), "--dist", workspace.dist, ...args], {
    encoding: "utf8",
    env: { ...process.env, DANACO_NEXUS_2_WEBSITE_ROOT: workspace.root, GITHUB_EVENT_NAME: "pull_request", ...env },
  });
  return { code: result.status, output: `${result.stdout}${result.stderr}` };
}

const sitemap = readData("sitemap.json");

/** Strony generowane z danych (poza sitemap.json), które mają dawne adresy. */
const DYNAMIC_PAGES = ["/premium/ai"];

/** site-urls.json zgodny z mapą witryny: każda strona stała z jej dawnymi adresami. */
export const SITE_URLS = { addresses: [...sitemap.pages.map((entry) => entry.path), ...DYNAMIC_PAGES].map((address) => ({ address, previous: sitemap.previousPaths[address] ?? [] })) };

/** Pliki wariantu dla wszystkich stron stałych z mapy witryny (kanały jako pliki XML). */
export const sitemapFiles = (content = page()) =>
  Object.fromEntries([...sitemap.pages.map((entry) => entry.path), ...DYNAMIC_PAGES].filter((path) => path !== "/").map((path) => [/\.[a-z0-9]+$/.test(path) ? path.slice(1) : `${path.slice(1)}.html`, /\.[a-z0-9]+$/.test(path) ? "<feed/>" : content]));

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
