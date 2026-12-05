// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/builder.ts
// Responsibility:   Implements builder.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { polar, polygon } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

const HEXAGON_RADIUS = 21;
const hexagon = [0, 1, 2, 3, 4, 5].map((corner) =>
  polar(42, 41, HEXAGON_RADIUS, -90 + corner * 60),
);

export const builder = premiumMark(
  "builder",
  "Nexus Builder",
  "builder",
  strokeGlyph([{ closed: true, segments: polygon(hexagon) }]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
