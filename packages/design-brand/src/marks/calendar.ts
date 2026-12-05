// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/calendar.ts
// Responsibility:   Implements calendar.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { ORGANIZATION } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const calendar: Mark = {
  id: "calendar",
  productName: "Nexus Calendar",
  wordmark: nexusWord("calendar"),
  tile: ORGANIZATION,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    { segments: [move(27, 20), line(27, 30)] },
    { segments: [move(57, 20), line(57, 30)] },
    {
      closed: true,
      filled: true,
      segments: [move(20, 47), line(64, 47), line(64, 61), line(20, 61)],
    },
  ]),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
