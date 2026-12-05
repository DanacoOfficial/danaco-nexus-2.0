// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/contrast.ts
// Responsibility:   Implements contrast.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Kontrast według WCAG 2.2 (definicje „relative luminance” i „contrast ratio”).
 * Kolory z kanałem alfa są najpierw nakładane na tło, tak jak widzi je użytkownik.
 */

export interface Rgba {
  readonly r: number;
  readonly g: number;
  readonly b: number;
  readonly a: number;
}

const HEX_PATTERN = /^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i;

export function parseHexColor(hex: string): Rgba {
  if (!HEX_PATTERN.test(hex)) {
    throw new Error(`Nieprawidłowy kolor szesnastkowy: ${hex}`);
  }
  let digits = hex.slice(1);
  if (digits.length === 3) {
    digits = digits.replace(/./g, (digit) => digit + digit);
  }
  const channel = (index: number): number => parseInt(digits.slice(index, index + 2), 16);
  return {
    r: channel(0),
    g: channel(2),
    b: channel(4),
    a: digits.length === 8 ? channel(6) / 255 : 1,
  };
}

export function composite(foreground: Rgba, background: Rgba): Rgba {
  if (background.a !== 1) {
    throw new Error("Tło kontrastu musi być nieprzezroczyste");
  }
  const mix = (front: number, back: number): number =>
    Math.round(front * foreground.a + back * (1 - foreground.a));
  return {
    r: mix(foreground.r, background.r),
    g: mix(foreground.g, background.g),
    b: mix(foreground.b, background.b),
    a: 1,
  };
}

function linearize(channel8bit: number): number {
  const channel = channel8bit / 255;
  return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
}

export function relativeLuminance(color: Rgba): number {
  return 0.2126 * linearize(color.r) + 0.7152 * linearize(color.g) + 0.0722 * linearize(color.b);
}

/**
 * Funkcja zwraca stosunek kontrastu `foregroundHex` do `backgroundHex`. Półprzezroczyste tło jest najpierw
 * nakładane na `backdropHex` (domyślnie nieprzezroczysta musi być sama wartość tła).
 */
export function contrastRatio(
  foregroundHex: string,
  backgroundHex: string,
  backdropHex?: string,
): number {
  let background = parseHexColor(backgroundHex);
  if (backdropHex !== undefined) background = composite(background, parseHexColor(backdropHex));
  const foreground = composite(parseHexColor(foregroundHex), background);
  const first = relativeLuminance(foreground);
  const second = relativeLuminance(background);
  const [lighter, darker] = first >= second ? [first, second] : [second, first];
  return (lighter + 0.05) / (darker + 0.05);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
