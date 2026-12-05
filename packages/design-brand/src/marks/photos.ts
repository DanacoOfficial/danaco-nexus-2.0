// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { archSegments, strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { DATA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

const HORIZON_Y = 53;

export const photos: Mark = {
  id: "photos",
  productName: "Nexus Photos",
  wordmark: nexusWord("photos"),
  tile: DATA,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    { segments: archSegments() },
    { segments: [move(17, HORIZON_Y), line(67, HORIZON_Y)] },
  ]),
  inRegistry: true,
};
