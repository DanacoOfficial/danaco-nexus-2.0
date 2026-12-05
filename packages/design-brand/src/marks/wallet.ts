// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/wallet.ts
// Responsibility:   Implements wallet.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move } from "../geometry/path.js";
import { FINANCE } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const wallet: Mark = {
  id: "wallet",
  productName: "Nexus Wallet",
  wordmark: nexusWord("wallet"),
  tile: FINANCE,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    { segments: [move(20, 21), line(48, 21), arc(48, 30, 9, 270, 450), line(20, 39)] },
    {
      closed: true,
      filled: true,
      segments: [move(19, 53), line(65, 53), line(65, 65), line(19, 65)],
    },
  ]),
  inRegistry: true,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
