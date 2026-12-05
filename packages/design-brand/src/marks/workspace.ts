// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/marks/workspace.ts
// Responsibility:   Implements workspace.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

export const workspace = premiumMark(
  "workspace",
  "Nexus Workspace",
  "workspace",
  strokeGlyph([
    {
      closed: true,
      segments: [move(21, 24), line(63, 24), line(63, 58), line(21, 58)],
    },
    { segments: [move(42, 24), line(42, 58)] },
  ]),
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
