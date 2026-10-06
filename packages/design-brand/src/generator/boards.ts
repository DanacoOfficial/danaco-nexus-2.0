import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { boardAssets } from "./direction-boards.js";

/** Zapisuje plansze kierunków 1-3 (jasne i ciemne tło) w `outputDirectory`; nie wchodzą do paczki. */
export async function writeBoards(outputDirectory: string): Promise<number> {
  const assets = boardAssets();
  for (const asset of assets) {
    const target = join(outputDirectory, asset.path);
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, asset.content);
  }
  return assets.length;
}
