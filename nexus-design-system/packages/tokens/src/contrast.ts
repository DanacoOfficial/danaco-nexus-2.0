/**
 * Kontrast według WCAG 2.2 (definicje „relative luminance” i „contrast ratio”).
 * Kolory z kanałem alfa są najpierw nakładane na tło — tak widzi je użytkownik.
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
    digits = [...digits].map((d) => d + d).join('');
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
    throw new Error('Tło kontrastu musi być nieprzezroczyste');
  }
  const mix = (f: number, b: number): number =>
    Math.round(f * foreground.a + b * (1 - foreground.a));
  return {
    r: mix(foreground.r, background.r),
    g: mix(foreground.g, background.g),
    b: mix(foreground.b, background.b),
    a: 1,
  };
}

function linearize(channel8bit: number): number {
  const c = channel8bit / 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

export function relativeLuminance(color: Rgba): number {
  return 0.2126 * linearize(color.r) + 0.7152 * linearize(color.g) + 0.0722 * linearize(color.b);
}

export function contrastRatio(foregroundHex: string, backgroundHex: string): number {
  const background = parseHexColor(backgroundHex);
  const foreground = composite(parseHexColor(foregroundHex), background);
  const l1 = relativeLuminance(foreground);
  const l2 = relativeLuminance(background);
  const [lighter, darker] = l1 >= l2 ? [l1, l2] : [l2, l1];
  return (lighter + 0.05) / (darker + 0.05);
}
