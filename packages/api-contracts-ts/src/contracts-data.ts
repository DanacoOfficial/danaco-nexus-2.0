// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/contracts-data.ts
// Responsibility:   Implements contracts-data.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const packageDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const repositoryContracts = join(packageDir, "..", "..", "contracts", "schemas");

/** W zbudowanym pakiecie pliki leżą w `data/`; w drzewie źródłowym czytane są z `contracts/` repozytorium. */
export function contractsDir(): string {
  const bundled = join(packageDir, "data");
  return existsSync(bundled) ? bundled : repositoryContracts;
}

const cache = new Map<string, unknown>();

export function loadJson<T = unknown>(relativePath: string): T {
  if (!cache.has(relativePath)) {
    cache.set(relativePath, JSON.parse(readFileSync(join(contractsDir(), relativePath), "utf-8")));
  }
  return cache.get(relativePath) as T;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
