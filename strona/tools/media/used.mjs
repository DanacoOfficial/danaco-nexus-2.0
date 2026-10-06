import { readFileSync } from "node:fs";
import { join } from "node:path";
import { usedMediaFiles } from "../../apps/web/src/lib/media.js";

/** Pliki mediów, do których odwołują się strony: pozycje (home, Free, Premium) i strona Premium. */
export function collectUsedMedia(products) {
  const entries = [products.home, ...products.aplikacje, ...products.premium.uslugi];
  const media = [...entries.flatMap((entry) => entry.media ?? []), ...(products.premium.strona?.media ?? [])];
  return [...new Set(usedMediaFiles(media))].sort();
}

export function readUsedMedia(root) {
  const products = JSON.parse(readFileSync(join(root, "apps/web/src/data/products.json"), "utf8"));
  const manifest = JSON.parse(readFileSync(join(root, "deploy/media.json"), "utf8"));
  return { files: collectUsedMedia(products), manifest };
}
