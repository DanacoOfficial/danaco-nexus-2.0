import { strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

const bar = (x: number, top: number, bottom: number) => ({
  segments: [move(x, top), line(x, bottom)],
});

export const audio = premiumMark(
  "audio",
  "Nexus Audio",
  "audio",
  strokeGlyph([bar(24, 36, 46), bar(42, 24, 58), bar(60, 31, 51)]),
);
