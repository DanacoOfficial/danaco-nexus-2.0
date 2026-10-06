import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move, polar } from "../geometry/path.js";
import { LAGUNA } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

const CENTER = 37;
const RING_START = polar(CENTER, CENTER, 19, 45);

export const search: Mark = {
  id: "search",
  productName: "Nexus Search",
  wordmark: nexusWord("search"),
  tile: LAGUNA,
  glyphPaint: "white",
  glyphShadow: true,
  glyph: strokeGlyph([
    {
      segments: [
        move(CENTER + 19, CENTER),
        arc(CENTER, CENTER, 19, 0, 180),
        arc(CENTER, CENTER, 19, 180, 360),
      ],
    },
    { segments: [move(RING_START.x, RING_START.y), line(65, 65)] },
  ]),
  inRegistry: true,
};
