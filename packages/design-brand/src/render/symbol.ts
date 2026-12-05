// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/render/symbol.ts
// Responsibility:   Implements symbol.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { n } from "../number-text.js";
import { GRID_SIZE, superellipsePath } from "../geometry/tile.js";
import { GLYPH_COLOR, HIGHLIGHT_OPACITY } from "../gradients.js";
import type { Gradient } from "../gradients.js";
import type { Mark } from "../marks/types.js";
import { glyphMarkup } from "./glyph.js";

export const SMALL_GRID_SIZE = 16;
export const SMALL_TILE_EXPONENT = 3.6;
export const SHADOW_OFFSET_Y = 1.2;
export const SHADOW_BLUR = 1.4;
export const SHADOW_OPACITY = 0.3;

const GLYPH_GRADIENT_FROM = 14;
const GLYPH_GRADIENT_TO = 70;

const svgOpen = (mark: Mark, size: number): string =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n(size)} ${n(size)}" role="img" aria-label="${mark.productName}"><title>${mark.productName}</title>`;

function linearGradient(id: string, gradient: Gradient, userSpace: boolean): string {
  const stops = gradient.stops
    .map(([offset, color]) => `<stop offset="${n(offset)}" stop-color="${color}"/>`)
    .join("");
  const from = n(GLYPH_GRADIENT_FROM);
  const to = n(GLYPH_GRADIENT_TO);
  const box = userSpace
    ? ` gradientUnits="userSpaceOnUse" x1="${from}" y1="${from}" x2="${to}" y2="${to}"`
    : ' x1="0" y1="0" x2="1" y2="1"';
  return `<linearGradient id="${id}"${box}>${stops}</linearGradient>`;
}

function shadowFilter(): string {
  return `<filter id="glyph-shadow" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="${n(SHADOW_OFFSET_Y)}" stdDeviation="${n(SHADOW_BLUR)}" flood-color="#000000" flood-opacity="${n(SHADOW_OPACITY)}"/></filter>`;
}

export function definitions(mark: Mark): string {
  const shine = `<radialGradient id="shine" cx="0.25" cy="0.12" r="0.75"><stop offset="0" stop-color="#FFFFFF" stop-opacity="${n(HIGHLIGHT_OPACITY)}"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>`;
  const parts = [linearGradient("tile", mark.tile, false), shine];
  if (mark.glyphPaint !== "white") {
    parts.push(linearGradient("glyph", mark.glyphPaint, true));
  }
  if (mark.glyphShadow) {
    parts.push(shadowFilter());
  }
  return `<defs>${parts.join("")}</defs>`;
}

export function coloredGlyph(mark: Mark): string {
  const paint = mark.glyphPaint === "white" ? GLYPH_COLOR : "url(#glyph)";
  const markup = glyphMarkup(mark.glyph, paint);
  return mark.glyphShadow ? `<g filter="url(#glyph-shadow)">${markup}</g>` : markup;
}

/** Funkcja zwraca zawartość sygnetu pełnobarwnego bez elementu `svg`: definicje, kafel, blask i glif. */
export function symbolBody(mark: Mark): string {
  const tile = superellipsePath();
  return `${definitions(mark)}<path fill="url(#tile)" d="${tile}"/><path fill="url(#shine)" d="${tile}"/>${coloredGlyph(mark)}`;
}

/** Funkcja zwraca sygnet pełnobarwny: kafel z gradientem rodziny, blask i glif. */
export function colorSymbolSvg(mark: Mark): string {
  return `${svgOpen(mark, GRID_SIZE)}${symbolBody(mark)}</svg>\n`;
}

/**
 * Sygnet na siatce 16 px (favicon, ikony do 24 px): kafel n = 3,6 zamiast 4,6, bo przy tak małym
 * rozmiarze superelipsa 4,6 zlewa się z kwadratem; glif ten sam, skalowany.
 */
export function smallSymbolSvg(mark: Mark): string {
  const tile = superellipsePath(SMALL_GRID_SIZE, SMALL_TILE_EXPONENT);
  const scale = n(SMALL_GRID_SIZE / GRID_SIZE);
  return `${svgOpen(mark, SMALL_GRID_SIZE)}${definitions(mark)}<path fill="url(#tile)" d="${tile}"/><path fill="url(#shine)" d="${tile}"/><g transform="scale(${scale})">${coloredGlyph(mark)}</g></svg>\n`;
}

/** Funkcja zwraca sygnet jednobarwny: kafel w `currentColor` z wyciętym glifem (druk, grawer, ikony systemowe). */
export function monoSymbolSvg(mark: Mark): string {
  const size = n(GRID_SIZE);
  const cutout = glyphMarkup(mark.glyph, "#000000");
  return `${svgOpen(mark, GRID_SIZE)}<defs><mask id="cutout" maskUnits="userSpaceOnUse" x="0" y="0" width="${size}" height="${size}"><rect width="${size}" height="${size}" fill="#FFFFFF"/>${cutout}</mask></defs><path fill="currentColor" mask="url(#cutout)" d="${superellipsePath()}"/></svg>\n`;
}

/** Funkcja zwraca sam glif w `currentColor`: warstwę jednobarwną Androida i szablon paska systemowego. */
export function glyphOnlySvg(mark: Mark): string {
  return `${svgOpen(mark, GRID_SIZE)}${glyphMarkup(mark.glyph, "currentColor")}</svg>\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
