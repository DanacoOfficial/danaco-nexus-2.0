// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/manifest.ts
// Responsibility:   Implements manifest.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { MARKS } from "../marks/index.js";
import type { Mark } from "../marks/types.js";
import type { Asset, Distribution } from "./types.js";
import { ICONS_DIRECTORY, assetDirectory } from "./vector-assets.js";

export interface ManifestFile {
  readonly path: string;
  readonly sha256: string;
  readonly bytes: number;
  readonly distribution: Distribution;
}

export interface ManifestEntry {
  readonly productName: string;
  readonly gradient: string;
  readonly files: readonly ManifestFile[];
}

export interface Manifest {
  readonly version: string;
  readonly marks: Readonly<Record<string, ManifestEntry>>;
  readonly icons: Readonly<Record<string, string>>;
}

function packageVersion(): string {
  const file = fileURLToPath(new URL("../../package.json", import.meta.url));
  const parsed: unknown = JSON.parse(readFileSync(file, "utf8"));
  if (typeof parsed !== "object" || parsed === null || !("version" in parsed)) {
    throw new Error("package.json nie zawiera pola version");
  }
  return String(parsed.version);
}

function describe(asset: Asset): ManifestFile {
  const bytes = Buffer.from(asset.content);
  return {
    path: asset.path,
    sha256: createHash("sha256").update(bytes).digest("hex"),
    bytes: bytes.length,
    distribution: asset.distribution,
  };
}

function belongsTo(mark: Mark, asset: Asset): boolean {
  return (
    asset.path.startsWith(`${assetDirectory(mark)}/`) ||
    asset.path === `${ICONS_DIRECTORY}/${mark.id}.svg`
  );
}

/** Wykaz plików każdego znaku z sumami SHA-256; stały porządek, więc ten sam wynik przy tych samych wejściach. */
export function buildManifest(assets: readonly Asset[], marks: readonly Mark[] = MARKS): Manifest {
  const entries = marks.map((mark): [string, ManifestEntry] => [
    mark.id,
    {
      productName: mark.productName,
      gradient: mark.tile.id,
      files: assets
        .filter((asset) => belongsTo(mark, asset))
        .map(describe)
        .sort((first, second) => first.path.localeCompare(second.path)),
    },
  ]);
  const icons = marks
    .filter((mark) => mark.inRegistry)
    .map((mark): [string, string] => [mark.id, `${ICONS_DIRECTORY}/${mark.id}.svg`]);
  return {
    version: packageVersion(),
    marks: Object.fromEntries(entries),
    icons: Object.fromEntries(icons),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
