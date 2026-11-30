// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { archSegments, strokeGlyph } from "../geometry/glyph.js";
import { premiumMark } from "./premium-tile.js";

export const premium = premiumMark(
  "premium",
  "Nexus Premium",
  "premium",
  strokeGlyph([{ segments: archSegments() }]),
);
