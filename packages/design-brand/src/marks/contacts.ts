// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/contacts.ts
// Responsibility:   Implements contacts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move } from "../geometry/path.js";
import { DOT_RADIUS } from "../geometry/tile.js";
import { ORGANIZATION } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const contacts: Mark = {
  id: "contacts",
  productName: "Nexus Contacts",
  wordmark: nexusWord("contacts"),
  tile: ORGANIZATION,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph(
    [{ segments: [move(23, 64), line(23, 61), arc(42, 61, 19, 180, 360), line(61, 64)] }],
    [{ cx: 42, cy: 27, r: DOT_RADIUS }],
  ),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
