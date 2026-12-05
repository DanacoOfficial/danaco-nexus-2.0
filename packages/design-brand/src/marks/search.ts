// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/search.ts
// Responsibility:   Implements search.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move, polar } from "../geometry/path.js";
import { LAGUNA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

const CENTER = 37;
const RING_START = polar(CENTER, CENTER, 19, 45);

export const search: Mark = {
  id: "search",
  productName: "Nexus Search",
  wordmark: nexusWord("search"),
  tile: LAGUNA,
  glyphPaint: "white",
  glyphShadow: true,
  glyph: strokeGlyph([
    {
      segments: [
        move(CENTER + 19, CENTER),
        arc(CENTER, CENTER, 19, 0, 180),
        arc(CENTER, CENTER, 19, 180, 360),
      ],
    },
    { segments: [move(RING_START.x, RING_START.y), line(65, 65)] },
  ]),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
