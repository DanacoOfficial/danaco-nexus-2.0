// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/video.ts
// Responsibility:   Implements video.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { polygon } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

export const video = premiumMark(
  "video",
  "Nexus Video",
  "video",
  strokeGlyph([
    {
      closed: true,
      filled: true,
      segments: polygon([
        { x: 29, y: 23 },
        { x: 29, y: 59 },
        { x: 61, y: 41 },
      ]),
    },
  ]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
