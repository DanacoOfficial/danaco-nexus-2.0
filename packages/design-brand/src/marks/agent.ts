// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/agent.ts
// Responsibility:   Implements agent.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { archSegments, centerDot, strokeGlyph } from "../geometry/glyph.js";
import { premiumMark } from "./premium-tile.js";

const GLOW_OPACITY = 0.3;

/** Znak zawiera punkt w Aurora z poświatą: łuk obrysowy o obniżonej krycie wokół środka znaku. */
export const agent = premiumMark(
  "agent",
  "Agent Nexus",
  "agent",
  strokeGlyph([{ segments: archSegments(), opacity: GLOW_OPACITY }], [centerDot()]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
