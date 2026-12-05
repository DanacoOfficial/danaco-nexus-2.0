// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/premium-tile.ts
// Responsibility:   Implements premium-tile.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { AURORA, NIGHT } from "../gradients.js";
import type { Glyph } from "../geometry/glyph.js";
import { nexusWord } from "./types.js";
import type { Mark, MarkId } from "./types.js";

/** Znaki Premium: kafel Night i glif w Aurora, bez cienia (kontrast Aurory na Night sprawdza test). */
export function premiumMark(id: MarkId, productName: string, product: string, glyph: Glyph): Mark {
  return {
    id,
    productName,
    wordmark: nexusWord(product),
    tile: NIGHT,
    glyphPaint: AURORA,
    glyphShadow: false,
    glyph,
    inRegistry: id !== "premium",
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
