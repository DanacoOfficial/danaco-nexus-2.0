// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/scripts/generate-types.mjs
// Responsibility:   Implements generate-types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Generuje src/generated/timeline.ts z JSON Schema w contracts/schemas/ai/media-timeline.
// Z flagą --check nie zapisuje pliku, tylko kończy się błędem, gdy plik jest nieaktualny.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { compileFromFile } from "json-schema-to-typescript";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const schemaPath = resolve(packageDir, "../../contracts/schemas/ai/media-timeline/timeline-1.json");
const outputPath = resolve(packageDir, "src/generated/timeline.ts");

const banner =
  "// Plik generowany poleceniem `pnpm generate` z contracts/schemas/ai/media-timeline/timeline-1.json; nie edytować ręcznie.";
const generated = await compileFromFile(schemaPath, {
  bannerComment: banner,
  additionalProperties: false,
  unreachableDefinitions: true,
  format: true,
});

if (process.argv.includes("--check")) {
  const current = await readFile(outputPath, "utf8").catch(() => "");
  if (current !== generated) {
    console.error("src/generated/timeline.ts jest nieaktualny wobec schematu: uruchom `pnpm generate`.");
    process.exit(1);
  }
} else {
  await mkdir(dirname(outputPath), { recursive: true });
  await writeFile(outputPath, generated, "utf8");
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
