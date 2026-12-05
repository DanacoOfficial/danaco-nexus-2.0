// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/render/variants.ts
// Responsibility:   Implements variants.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { glyphBounds } from "../geometry/glyph.js";
import { GRID_SIZE, superellipsePath } from "../geometry/tile.js";
import type { Mark } from "../marks/types.js";
import { n } from "../number-text.js";
import { glyphMarkup } from "./glyph.js";
import { coloredGlyph, definitions, symbolBody } from "./symbol.js";

export const MASKABLE_SAFE_RADIUS = 0.4;
export const ANDROID_SAFE_RADIUS = 33 / 108;
export const MACOS_ICON_SIZE = 1024;
const MACOS_SHAPE_OFFSET = 100;
const MACOS_SHAPE_SIZE = 824;
const CENTER = GRID_SIZE / 2;

const svgOpen = (size: number): string =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n(size)} ${n(size)}">`;

/** Skala, przy której najdalszy narożnik obrysu glifu mieści się w kole o promieniu `radiusRatio` pola. */
export function fitScale(mark: Mark, radiusRatio: number): number {
  const bounds = glyphBounds(mark.glyph);
  const farthest = Math.max(
    ...[bounds.minX, bounds.maxX].flatMap((x) =>
      [bounds.minY, bounds.maxY].map((y) => Math.hypot(x - CENTER, y - CENTER)),
    ),
  );
  return Math.min(1, (radiusRatio * GRID_SIZE) / farthest);
}

const scaledAroundCenter = (content: string, scale: number): string => {
  const shift = n(CENTER * (1 - scale));
  return `<g transform="translate(${shift} ${shift}) scale(${n(scale)})">${content}</g>`;
};

/** Pełne pole bez zaokrągleń (iOS, Google Play, PWA maskable): system sam przycina kształt. */
export function fullBleedSvg(mark: Mark, radiusRatio = 1): string {
  const size = n(GRID_SIZE);
  const glyph = scaledAroundCenter(coloredGlyph(mark), fitScale(mark, radiusRatio));
  return `${svgOpen(GRID_SIZE)}${definitions(mark)}<rect width="${size}" height="${size}" fill="url(#tile)"/><rect width="${size}" height="${size}" fill="url(#shine)"/>${glyph}</svg>`;
}

/** Funkcja zwraca warstwę tła ikony adaptacyjnej Androida: sam gradient rodziny. */
export function androidBackgroundSvg(mark: Mark): string {
  const size = n(GRID_SIZE);
  return `${svgOpen(GRID_SIZE)}${definitions(mark)}<rect width="${size}" height="${size}" fill="url(#tile)"/><rect width="${size}" height="${size}" fill="url(#shine)"/></svg>`;
}

/** Funkcja zwraca warstwę pierwszego planu: glif w strefie bezpiecznej 66 dp ze 108 dp. */
export function androidForegroundSvg(mark: Mark): string {
  const glyph = scaledAroundCenter(coloredGlyph(mark), fitScale(mark, ANDROID_SAFE_RADIUS));
  return `${svgOpen(GRID_SIZE)}${definitions(mark)}${glyph}</svg>`;
}

/** Warstwa jednobarwna (motyw ikon Androida 13+): czarna sylwetka glifu, system ją barwi. */
export function androidMonochromeSvg(mark: Mark): string {
  const glyph = scaledAroundCenter(
    glyphMarkup(mark.glyph, "#000000"),
    fitScale(mark, ANDROID_SAFE_RADIUS),
  );
  return `${svgOpen(GRID_SIZE)}${glyph}</svg>`;
}

/**
 * Ikona macOS 11+: pole 1024 px, kształt 824 px z marginesem 100 px i cieniem rzucanym w dół
 * (siatka Apple); kafel jest już zaokrąglony, więc sygnet skalujemy do obszaru kształtu.
 */
export function macosIconSvg(mark: Mark): string {
  const scale = n(MACOS_SHAPE_SIZE / GRID_SIZE);
  const offset = n(MACOS_SHAPE_OFFSET);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n(MACOS_ICON_SIZE)} ${n(MACOS_ICON_SIZE)}"><defs><filter id="macos-shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#000000" flood-opacity="0.3"/></filter></defs><g filter="url(#macos-shadow)"><g transform="translate(${offset} ${offset}) scale(${scale})">${symbolBody(mark)}</g></g></svg>`;
}

export { superellipsePath };

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
