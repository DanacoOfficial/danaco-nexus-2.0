import { archSegments, centerDot, strokeGlyph } from "../geometry/glyph.js";
import { premiumMark } from "./premium-tile.js";

const GLOW_OPACITY = 0.3;

/** Punkt w Aurora z poświatą: łuk obrysowy o obniżonej krycie wokół środka znaku. */
export const agent = premiumMark(
  "agent",
  "Agent Nexus",
  "agent",
  strokeGlyph([{ segments: archSegments(), opacity: GLOW_OPACITY }], [centerDot()]),
);
