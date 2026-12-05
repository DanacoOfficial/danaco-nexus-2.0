// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/addresses.mjs
// Responsibility:   Implements addresses.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, readJson, root } from "./shared.mjs";

const sitemap = readJson(join(root, "apps/home-site/src/data/sitemap.json"));
const dist = distDirectory();
const siteUrlsPath = join(dist, "..", "site-urls.json");
const errors = [];
const contentPath = join(inputsDirectory, "content.json");
const KIND_PATHS = { knowledge: "/wiedza", blog: "/blog", page: "/pages" };

/** Plik strony w wariancie: adres z rozszerzeniem (kanały) to plik, pozostałe adresy to {adres}.html. */
const fileOf = (address) => (address === "/" ? "index.html" : /\.[a-z0-9]+$/.test(address) ? address.slice(1) : `${address.slice(1)}.html`);
const contentAddress = (item) => (item.kind === "pomoc" ? `/help/${item.app}/${item.slug}` : `${KIND_PATHS[item.kind]}/${item.slug}`);

if (!existsSync(siteUrlsPath)) errors.push("brak site-urls.json obok katalogów wariantów (uruchom build:both)");
else {
  const { addresses } = readJson(siteUrlsPath);
  const byAddress = new Map(addresses.map((entry) => [entry.address, entry]));
  const seen = new Map();
  for (const entry of addresses) {
    if (!existsSync(join(dist, fileOf(entry.address)))) errors.push(`adres ${entry.address} nie ma strony w wariancie`);
    for (const previous of entry.previous) {
      if (seen.has(previous)) errors.push(`dawny adres ${previous} powtórzony (${seen.get(previous)} i ${entry.address})`);
      seen.set(previous, entry.address);
    }
  }
  for (const [address, previous] of Object.entries(sitemap.previousPaths)) {
    const entry = byAddress.get(address);
    if (!entry) errors.push(`strona ${address} z dawnymi adresami nie ma wpisu w site-urls.json`);
    else for (const old of previous) if (!entry.previous.includes(old)) errors.push(`dawny adres ${old} strony ${address} nie ma wpisu`);
  }
  if (existsSync(contentPath)) {
    for (const item of readJson(contentPath).items) {
      const entry = byAddress.get(contentAddress(item));
      if (!entry) errors.push(`pozycja ${item.kind}/${item.slug} nie ma wpisu w site-urls.json`);
      else for (const old of item.former_urls) if (!entry.previous.includes(old)) errors.push(`dawny adres ${old} pozycji ${entry.address} nie ma wpisu`);
    }
  }
  for (const page of sitemap.pages) if (!byAddress.has(page.path)) errors.push(`strona stała ${page.path} nie ma wpisu w site-urls.json`);
}
finish("addresses-covered", errors, "każda strona stała i dawny adres ma wpis, 0 duplikatów");

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
