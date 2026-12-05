// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/ai.ts
// Responsibility:   Implements ai.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { archSegments, centerDot, strokeGlyph } from "../geometry/glyph.js";
import { premiumMark } from "./premium-tile.js";

export const ai = premiumMark(
  "ai",
  "Nexus AI",
  "ai",
  strokeGlyph([{ segments: archSegments() }], [centerDot()]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
