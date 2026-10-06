import { AURORA, NIGHT } from "../gradients.js";
import type { Glyph } from "../geometry/glyph.js";
import { nexusWord } from "./types.js";
import type { Mark, MarkId } from "./types.js";

/** Znaki Premium: kafel Night i glif w Aurora, bez cienia (kontrast Aurory na Night sprawdza test). */
export function premiumMark(id: MarkId, productName: string, product: string, glyph: Glyph): Mark {
  return {
    id,
    productName,
    wordmark: nexusWord(product),
    tile: NIGHT,
    glyphPaint: AURORA,
    glyphShadow: false,
    glyph,
    inRegistry: id !== "premium",
  };
}
