// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/chat.ts
// Responsibility:   Implements chat.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move } from "../geometry/path.js";
import { COMMUNICATION } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const chat: Mark = {
  id: "chat",
  productName: "Nexus Chat",
  wordmark: nexusWord("chat"),
  tile: COMMUNICATION,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    {
      segments: [
        move(23, 52),
        line(23, 41),
        arc(42, 41, 19, 180, 360),
        line(61, 56),
        arc(51, 56, 10, 0, 90),
        line(38, 66),
      ],
    },
  ]),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
