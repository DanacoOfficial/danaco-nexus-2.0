// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { renderNodes } from "../svg.ts";
import type { CatalogIcon } from "./catalog.ts";

export const SPRITE_ID_PREFIX = "nx-icon-";

export function buildSprite(icons: readonly CatalogIcon[]): string {
  const symbols = icons.map(
    ({ entry, nodes }) =>
      `<symbol id="${SPRITE_ID_PREFIX}${entry.name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${renderNodes(nodes)}</symbol>`,
  );
  return `<svg xmlns="http://www.w3.org/2000/svg" hidden>\n${symbols.join("\n")}\n</svg>\n`;
}
