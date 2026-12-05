// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/write.ts
// Responsibility:   Implements write.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
