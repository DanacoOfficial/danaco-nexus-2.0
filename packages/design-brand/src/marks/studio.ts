// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { circle } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

export const studio = premiumMark(
  "studio",
  "Nexus Studio",
  "studio",
  strokeGlyph([{ segments: circle(32, 41, 13) }, { segments: circle(52, 41, 13) }]),
);
