import { archSegments, strokeGlyph } from "../geometry/glyph.js";
import { premiumMark } from "./premium-tile.js";

export const premium = premiumMark(
  "premium",
  "Nexus Premium",
  "premium",
  strokeGlyph([{ segments: archSegments() }]),
);
