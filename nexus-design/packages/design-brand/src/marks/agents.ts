import { strokeGlyph } from "../geometry/glyph.js";
import { DOT_RADIUS } from "../geometry/tile.js";
import { premiumMark } from "./premium-tile.js";

export const agents = premiumMark(
  "agents",
  "Nexus Agents",
  "agents",
  strokeGlyph(
    [],
    [
      { cx: 42, cy: 25, r: DOT_RADIUS },
      { cx: 25, cy: 56, r: DOT_RADIUS },
      { cx: 59, cy: 56, r: DOT_RADIUS },
    ],
  ),
);
