// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/nexus.ts
// Responsibility:   Implements nexus.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { archSegments, centerDot, strokeGlyph } from "../geometry/glyph.js";
import { AURORA } from "../gradients.js";
import type { Mark } from "./types.js";

export const nexus: Mark = {
  id: "nexus",
  productName: "Danaco Nexus",
  wordmark: [
    { text: "danaco", role: "product" },
    { text: "nexus", role: "brand" },
  ],
  tile: AURORA,
  glyphPaint: "white",
  glyphShadow: true,
  glyph: strokeGlyph([{ segments: archSegments() }], [centerDot()]),
  inRegistry: false,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
