import { strokeGlyph } from "../geometry/glyph.js";
import { polygon } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

export const video = premiumMark(
  "video",
  "Nexus Video",
  "video",
  strokeGlyph([
    {
      closed: true,
      filled: true,
      segments: polygon([
        { x: 29, y: 23 },
        { x: 29, y: 59 },
        { x: 61, y: 41 },
      ]),
    },
  ]),
);
