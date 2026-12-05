// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/src/generator/modules.ts
// Responsibility:   Implements modules.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { toPascalCase } from "../svg.ts";
import type { CatalogIcon } from "./catalog.ts";

const GENERATED_NOTE =
  "// Plik generowany poleceniem `pnpm --filter @nexus/design-icons generate` z svg/ i icons.json. Nie edytować ręcznie.";

export function buildNodesModule(icons: readonly CatalogIcon[]): string {
  const lines = icons.map(
    ({ entry, nodes }) => `  ${JSON.stringify(entry.name)}: ${JSON.stringify(nodes)},`,
  );
  return [
    GENERATED_NOTE,
    "",
    'import type { IconNode } from "../svg.ts";',
    "",
    "export const iconNodes = {",
    ...lines,
    "} as const satisfies Readonly<Record<string, readonly IconNode[]>>;",
    "",
  ].join("\n");
}

export function buildReactModule(icons: readonly CatalogIcon[]): string {
  const lines = icons.map(({ entry }) => {
    const component = `Icon${toPascalCase(entry.name)}`;
    return `export const ${component} = createIcon(${JSON.stringify(entry.name)});`;
  });
  return [
    GENERATED_NOTE,
    "",
    'import { createIcon } from "../react/create-icon.ts";',
    "",
    ...lines,
    "",
  ].join("\n");
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
