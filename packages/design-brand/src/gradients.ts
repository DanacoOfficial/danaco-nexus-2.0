// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/gradients.ts
// Responsibility:   Implements gradients.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type GradientStop = readonly [offset: number, color: string];

export interface Gradient {
  readonly id: string;
  readonly stops: readonly GradientStop[];
}

const evenly = (colors: readonly string[]): GradientStop[] =>
  colors.map((color, index) => [index / (colors.length - 1), color] as const);

export const AURORA: Gradient = {
  id: "aurora",
  stops: [
    [0, "#FF8A5B"],
    [0.38, "#F2528F"],
    [0.72, "#7B5CFF"],
    [1, "#3BA7FF"],
  ],
};

export const LAGUNA: Gradient = {
  id: "laguna",
  stops: [
    [0, "#16DDAB"],
    [0.4, "#12A4C9"],
    [0.75, "#1761FF"],
    [1, "#5932FF"],
  ],
};

export const COMMUNICATION: Gradient = {
  id: "communication",
  stops: evenly(["#E5603A", "#D63A78", "#9E3FD0"]),
};
export const DATA: Gradient = { id: "data", stops: evenly(["#0A6FC2", "#2C8FE8", "#4F6BF0"]) };
export const ORGANIZATION: Gradient = {
  id: "organization",
  stops: evenly(["#0B7A5C", "#13996F", "#2F8F3A"]),
};
export const SECURITY: Gradient = { id: "security", stops: evenly(["#2A2540", "#4928A5"]) };
export const FINANCE: Gradient = {
  id: "finance",
  stops: evenly(["#8C5A06", "#B07A12", "#7A4300"]),
};
export const NIGHT: Gradient = { id: "night", stops: evenly(["#15131A", "#2A2540"]) };

export const GLYPH_COLOR = "#FFFFFF";
export const HIGHLIGHT_OPACITY = 0.3;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
