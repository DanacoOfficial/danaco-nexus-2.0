// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/render/lockup.ts
// Responsibility:   Implements lockup.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import opentype from "opentype.js";
import { n } from "../number-text.js";
import type { Mark } from "../marks/types.js";
import { symbolBody } from "./symbol.js";

export type Theme = "light" | "dark";

const PALETTE = {
  light: { brand: "#1D1B22", product: "#787B87" },
  dark: { brand: "#F9FAFE", product: "#9A9EA9" },
} as const;

const SYMBOL_SIZE = 80;
const SYMBOL_TOP = 10;
const TEXT_X = 104;
const BASELINE_Y = 67;
const FONT_SIZE = 56;
const LETTER_SPACING = -0.025;
const VIEWBOX_HEIGHT = 100;
const END_MARGIN = 6;

function loadFont(file: string) {
  const bytes = readFileSync(fileURLToPath(new URL(`../../fonts/${file}`, import.meta.url)));
  return opentype.parse(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
}

const FONTS = { brand: loadFont("figtree-bold.ttf"), product: loadFont("figtree-medium.ttf") };

/** Funkcja zwraca logo poziome: sygnet i napis zamieniony na kontury (bez zależności od kroju w przeglądarce). */
export function lockupSvg(mark: Mark, theme: Theme): string {
  const options = { letterSpacing: LETTER_SPACING };
  let cursor = TEXT_X;
  const words: string[] = [];
  for (const part of mark.wordmark) {
    const font = FONTS[part.role];
    const path = font.getPath(part.text, cursor, BASELINE_Y, FONT_SIZE, options).toPathData(2);
    words.push(`<path fill="${PALETTE[theme][part.role]}" d="${path}"/>`);
    cursor += font.getAdvanceWidth(`${part.text} `, FONT_SIZE, options);
  }
  const width = Math.ceil(cursor - FONT_SIZE * 0.2 + END_MARGIN);
  const scale = n(SYMBOL_SIZE / 84);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n(width)} ${n(VIEWBOX_HEIGHT)}" role="img" aria-label="${mark.productName}"><title>${mark.productName}</title><g transform="translate(0 ${n(SYMBOL_TOP)}) scale(${scale})">${symbolBody(mark)}</g>${words.join("")}</svg>\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
