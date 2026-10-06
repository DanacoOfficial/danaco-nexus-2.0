import { strokeGlyph } from "../geometry/glyph.js";
import { circle } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

export const studio = premiumMark(
  "studio",
  "Nexus Studio",
  "studio",
  strokeGlyph([{ segments: circle(32, 41, 13) }, { segments: circle(52, 41, 13) }]),
);
