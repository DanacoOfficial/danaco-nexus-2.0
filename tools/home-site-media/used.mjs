import { readFileSync } from "node:fs";
import { join } from "node:path";
import { usedMediaFiles } from "../../apps/home-site/src/lib/media.js";

/** Pliki mediów, do których odwołują się strony: pozycje (home, Free, Premium) i strona Premium. */
export function collectUsedMedia(products) {
  const entries = [products.home, ...products.apps, ...products.premium.services];
  const media = [...entries.flatMap((entry) => entry.media ?? []), ...(products.premium.page?.media ?? [])];
  return [...new Set(usedMediaFiles(media))].sort();
}

export function readUsedMedia(root) {
  const products = JSON.parse(readFileSync(join(root, "apps/home-site/src/data/products.json"), "utf8"));
  const manifest = JSON.parse(readFileSync(join(root, "apps/home-site/media-manifest.json"), "utf8"));
  return { files: collectUsedMedia(products), manifest };
}
