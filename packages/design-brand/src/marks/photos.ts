import { archSegments, strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { DATA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

const HORIZON_Y = 53;

export const photos: Mark = {
  id: "photos",
  productName: "Nexus Photos",
  wordmark: nexusWord("photos"),
  tile: DATA,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    { segments: archSegments() },
    { segments: [move(17, HORIZON_Y), line(67, HORIZON_Y)] },
  ]),
  inRegistry: true,
};
