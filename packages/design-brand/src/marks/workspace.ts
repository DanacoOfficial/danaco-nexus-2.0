import { strokeGlyph } from "../geometry/glyph.js";
import { line, move } from "../geometry/path.js";
import { premiumMark } from "./premium-tile.js";

export const workspace = premiumMark(
  "workspace",
  "Nexus Workspace",
  "workspace",
  strokeGlyph([
    {
      closed: true,
      segments: [move(21, 24), line(63, 24), line(63, 58), line(21, 58)],
    },
    { segments: [move(42, 24), line(42, 58)] },
  ]),
);
