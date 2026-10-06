import { mkdir, rm, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { allAssets } from "./plan.js";
import { buildManifest } from "./manifest.js";

export const MANIFEST_FILE = "manifest.json";

/** Buduje wszystkie zasoby od zera w `outputDirectory` i zapisuje `manifest.json`. */
export async function writeAssets(outputDirectory: string): Promise<number> {
  const assets = allAssets();
  await rm(join(outputDirectory, "assets"), { recursive: true, force: true });
  await rm(join(outputDirectory, "icons"), { recursive: true, force: true });
  for (const asset of assets) {
    const target = join(outputDirectory, asset.path);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, asset.content);
  }
  const manifest = JSON.stringify(buildManifest(assets), null, 2);
  await writeFile(join(outputDirectory, MANIFEST_FILE), `${manifest}\n`);
  return assets.length;
}
