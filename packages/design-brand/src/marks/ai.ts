import { archSegments, centerDot, strokeGlyph } from "../geometry/glyph.js";
import { premiumMark } from "./premium-tile.js";

export const ai = premiumMark(
  "ai",
  "Nexus AI",
  "ai",
  strokeGlyph([{ segments: archSegments() }], [centerDot()]),
);
