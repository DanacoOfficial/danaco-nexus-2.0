// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/generator/direction-boards.ts
// Responsibility:   Implements direction-boards.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { AURORA, NIGHT } from "../gradients.js";
import type { Gradient } from "../gradients.js";
import { MARKS } from "../marks/index.js";
import type { Mark } from "../marks/types.js";
import { n } from "../number-text.js";
import { colorSymbolSvg, smallSymbolSvg } from "../render/symbol.js";
import type { Asset } from "./types.js";
import { release } from "./types.js";
import { renderPng } from "../raster/png.js";

export type BoardDirection = 1 | 2 | 3;
export type BoardTheme = "light" | "dark";

const CREAM: Gradient = {
  id: "cream",
  stops: [
    [0, "#FBF9F7"],
    [1, "#FBF9F7"],
  ],
};

const BACKGROUND = { light: "#FFFFFF", dark: "#0E0C12" } as const;
const LABEL = { light: "#1D1B22", dark: "#F9FAFE" } as const;

const SIZES = [512, 64, 32, 16] as const;
const PREVIEW_512 = 128;
const ROW_HEIGHT = 144;
const LABEL_WIDTH = 170;
const COLUMN_GAP = 28;
const HEADER_HEIGHT = 56;
const LIGHT_TILE_OUTLINE = "#D9D6DE";

const FAMILY_FOR_NEUTRAL: ReadonlySet<string> = new Set(["aurora", "night"]);

/** Wariant znaku w kierunku 1 albo 2; kierunek 3 to znaki bez zmian. */
export function directionMark(mark: Mark, direction: BoardDirection, theme: BoardTheme): Mark {
  if (direction === 3) {
    return mark;
  }
  if (direction === 1) {
    return { ...mark, tile: AURORA, glyphPaint: "white", glyphShadow: true };
  }
  const familyColor = FAMILY_FOR_NEUTRAL.has(mark.tile.id) ? AURORA : mark.tile;
  return {
    ...mark,
    tile: theme === "light" ? CREAM : NIGHT,
    glyphPaint: mark.glyphPaint === "white" ? familyColor : mark.glyphPaint,
    glyphShadow: false,
  };
}

const dataUri = (svg: string): string =>
  `data:image/svg+xml;base64,${Buffer.from(svg).toString("base64")}`;

function symbolImage(mark: Mark, size: number, x: number, y: number, outline: boolean): string {
  const shown = size === 512 ? PREVIEW_512 : size;
  const svg = size === 16 ? smallSymbolSvg(mark) : colorSymbolSvg(mark);
  const frame = outline
    ? `<rect x="${n(x)}" y="${n(y)}" width="${n(shown)}" height="${n(shown)}" rx="${n(shown * 0.22)}" fill="none" stroke="${LIGHT_TILE_OUTLINE}"/>`
    : "";
  return `${frame}<image x="${n(x)}" y="${n(y)}" width="${n(shown)}" height="${n(shown)}" href="${dataUri(svg)}"/>`;
}

/** Funkcja zwraca planszę kierunku: każdy znak w 512 (podgląd 1:4), 64, 32 i 16 px na jednym tle. */
export function directionBoardSvg(
  direction: BoardDirection,
  theme: BoardTheme,
  marks: readonly Mark[] = MARKS,
): string {
  const width =
    LABEL_WIDTH +
    SIZES.reduce((sum, size) => sum + (size === 512 ? PREVIEW_512 : size) + COLUMN_GAP, 0);
  const height = HEADER_HEIGHT + marks.length * ROW_HEIGHT;
  const label = LABEL[theme];
  const header = SIZES.map((size, index) => {
    const x =
      LABEL_WIDTH +
      SIZES.slice(0, index).reduce((sum, s) => sum + (s === 512 ? PREVIEW_512 : s) + COLUMN_GAP, 0);
    const text = size === 512 ? "512 px (podgląd 1:4)" : `${String(size)} px`;
    return `<text x="${n(x)}" y="36" font-family="sans-serif" font-size="13" fill="${label}">${text}</text>`;
  }).join("");
  const rows = marks
    .map((mark, row) => {
      const shown = directionMark(mark, direction, theme);
      const top = HEADER_HEIGHT + row * ROW_HEIGHT;
      const name = `<text x="16" y="${n(top + ROW_HEIGHT / 2)}" font-family="sans-serif" font-size="14" fill="${label}">${mark.productName}</text>`;
      const images = SIZES.map((size, index) => {
        const x =
          LABEL_WIDTH +
          SIZES.slice(0, index).reduce(
            (sum, s) => sum + (s === 512 ? PREVIEW_512 : s) + COLUMN_GAP,
            0,
          );
        const side = size === 512 ? PREVIEW_512 : size;
        return symbolImage(
          shown,
          size,
          x,
          top + (ROW_HEIGHT - side) / 2,
          shown.tile.id === "cream",
        );
      }).join("");
      return name + images;
    })
    .join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n(width)} ${n(height)}"><rect width="100%" height="100%" fill="${BACKGROUND[theme]}"/>${header}${rows}</svg>\n`;
}

export function boardAssets(marks: readonly Mark[] = MARKS): Asset[] {
  const directions: BoardDirection[] = [1, 2, 3];
  const themes: BoardTheme[] = ["light", "dark"];
  return directions.flatMap((direction) =>
    themes.map((theme) =>
      release(
        `boards/direction-${String(direction)}-${theme}.png`,
        renderPng(directionBoardSvg(direction, theme, marks), 1000, true),
      ),
    ),
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
