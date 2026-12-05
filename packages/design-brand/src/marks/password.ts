// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/password.ts
// Responsibility:   Implements password.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move } from "../geometry/path.js";
import { SECURITY } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const password: Mark = {
  id: "password",
  productName: "Nexus Password",
  wordmark: nexusWord("password"),
  tile: SECURITY,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    { segments: [move(29, 44), line(29, 33), arc(42, 33, 13, 180, 360), line(55, 44)] },
    {
      closed: true,
      filled: true,
      segments: [move(20, 42), line(64, 42), line(64, 64), line(20, 64)],
    },
  ]),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
