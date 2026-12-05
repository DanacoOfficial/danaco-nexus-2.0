// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/src/generator/generate.ts
// Responsibility:   Implements generate.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { loadCatalog } from "./catalog.ts";
import { buildNodesModule, buildReactModule } from "./modules.ts";
import { buildSprite } from "./sprite.ts";

export function buildGeneratedFiles(packageDir: string): Map<string, string> {
  const icons = loadCatalog(packageDir);
  return new Map([
    ["sprite.svg", buildSprite(icons)],
    ["src/generated/icon-nodes.ts", buildNodesModule(icons)],
    ["src/generated/react-icons.ts", buildReactModule(icons)],
  ]);
}

export function writeGeneratedFiles(packageDir: string): string[] {
  const files = buildGeneratedFiles(packageDir);
  for (const [relativePath, content] of files) {
    const target = join(packageDir, relativePath);
    mkdirSync(dirname(target), { recursive: true });
    writeFileSync(target, content);
  }
  return [...files.keys()];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
