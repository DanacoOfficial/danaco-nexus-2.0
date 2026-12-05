// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/audio.ts
// Responsibility:   Implements audio.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

const bar = (x: number, top: number, bottom: number) => ({
  segments: [move(x, top), line(x, bottom)],
});

export const audio = premiumMark(
  "audio",
  "Nexus Audio",
  "audio",
  strokeGlyph([bar(24, 36, 46), bar(42, 24, 58), bar(60, 31, 51)]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
