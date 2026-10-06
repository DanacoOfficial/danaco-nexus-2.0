import { strokeGlyph } from "../geometry/glyph.js";
import { arc, line, move } from "../geometry/path.js";
import { COMMUNICATION } from "../gradients.js";
import { nexusWord } from "./types.js";
import type { Mark } from "./types.js";

export const chat: Mark = {
  id: "chat",
  productName: "Nexus Chat",
  wordmark: nexusWord("chat"),
  tile: COMMUNICATION,
  glyphPaint: "white",
  glyphShadow: false,
  glyph: strokeGlyph([
    {
      segments: [
        move(23, 52),
        line(23, 41),
        arc(42, 41, 19, 180, 360),
        line(61, 56),
        arc(51, 56, 10, 0, 90),
        line(38, 66),
      ],
    },
  ]),
  inRegistry: true,
};
