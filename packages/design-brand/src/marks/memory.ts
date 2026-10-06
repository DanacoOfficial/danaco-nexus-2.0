import { archSegments, strokeGlyph } from "../geometry/glyph.js";
import { DOT_RADIUS } from "../geometry/tile.js";
import { premiumMark } from "./premium-tile.js";

export const memory = premiumMark(
  "memory",
  "Nexus Memory",
  "memory",
  strokeGlyph([{ segments: archSegments(56) }], [{ cx: 42, cy: 62, r: DOT_RADIUS }]),
);
