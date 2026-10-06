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
