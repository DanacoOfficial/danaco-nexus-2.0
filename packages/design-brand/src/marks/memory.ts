// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/memory.ts
// Responsibility:   Implements memory.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { archSegments, strokeGlyph } from "../geometry/glyph.js";
import { DOT_RADIUS } from "../geometry/tile.js";
import { premiumMark } from "./premium-tile.js";

export const memory = premiumMark(
  "memory",
  "Nexus Memory",
  "memory",
  strokeGlyph([{ segments: archSegments(56) }], [{ cx: 42, cy: 62, r: DOT_RADIUS }]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
