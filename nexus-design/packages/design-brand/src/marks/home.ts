import { archSegments, centerDot, strokeGlyph } from "../geometry/glyph.js";
import { AURORA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const home: Mark = {
  id: "home",
  productName: "Nexus Home",
  wordmark: nexusWord("home"),
  tile: AURORA,
  glyphPaint: "white",
  glyphShadow: true,
  glyph: strokeGlyph([{ segments: archSegments() }], [centerDot()]),
  inRegistry: true,
};
