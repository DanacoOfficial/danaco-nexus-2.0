import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, readJson, root } from "./shared.mjs";

const sitemap = readJson(join(root, "apps/web/src/data/sitemap.json"));
const dist = distDirectory();
const siteUrlsPath = join(dist, "..", "site-urls.json");
const errors = [];

if (!existsSync(siteUrlsPath)) errors.push("brak site-urls.json obok katalogów wariantów (uruchom build:both)");
else {
  const { addresses } = readJson(siteUrlsPath);
  const byAddress = new Map(addresses.map((entry) => [entry.address, entry]));
  const seen = new Map();
  for (const entry of addresses) {
    if (!existsSync(join(dist, entry.address === "/" ? "index.html" : `${entry.address.slice(1)}.html`))) errors.push(`adres ${entry.address} nie ma strony w wariancie`);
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
  for (const page of sitemap.pages) if (!byAddress.has(page.path)) errors.push(`strona stała ${page.path} nie ma wpisu w site-urls.json`);
}
finish("addresses-covered", errors, "każda strona stała i dawny adres ma wpis, 0 duplikatów");
