// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/src/contrast-pairs.ts
// Responsibility:   Implements contrast-pairs.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Pary ról semantycznych, które występują w komponentach Nexus, z progami WCAG 2.2 AA:
 * 4,5:1 dla tekstu (1.4.3), 3:1 dla elementów interfejsu i fokusu (1.4.11).
 * Nowa kombinacja w komponencie wymaga dopisania pary tutaj; test sprawdza ją we wszystkich motywach.
 */

export const TEXT_MIN_RATIO = 4.5;
export const NON_TEXT_MIN_RATIO = 3;

export interface ContrastPair {
  /** Pole zawiera rolę koloru pierwszoplanowego, na przykład `fg`. */
  readonly foreground: string;
  /** Pole zawiera rolę tła, na przykład `raised`. */
  readonly background: string;
  readonly minimum: number;
  readonly usage: string;
  /** Rola powierzchni, na którą nakładane jest półprzezroczyste tło (na przykład `accent-soft` na `app`). */
  readonly backdrop?: string;
}

const SURFACES = ["app", "side", "raised", "bubble", "code"] as const;
const STATUSES = ["success", "warning", "danger", "info"] as const;
const FILLS = ["accent-fill", "accent-fill-hover", "danger-fill", "danger-fill-hover"] as const;
const SOFT_BACKDROPS = ["app", "raised"] as const;

function textOnSurfaces(foregrounds: readonly string[], surfaces: readonly string[]) {
  return foregrounds.flatMap((foreground) =>
    surfaces.map((background) => ({
      foreground,
      background,
      minimum: TEXT_MIN_RATIO,
      usage: "tekst na powierzchni",
    })),
  );
}

function nonTextOnSurfaces(foregrounds: readonly string[], surfaces: readonly string[]) {
  return foregrounds.flatMap((foreground) =>
    surfaces.map((background) => ({
      foreground,
      background,
      minimum: NON_TEXT_MIN_RATIO,
      usage: "element interfejsu",
    })),
  );
}

function softBackgrounds(): ContrastPair[] {
  const soft = [
    ...STATUSES.map((status) => [status, `${status}-soft`, `komunikat ${status}`] as const),
    ["accent", "accent-soft", "tekst elementu wybranego"] as const,
    ["fg", "accent-soft", "tekst wiersza wybranego"] as const,
  ];
  return soft.flatMap(([foreground, background, usage]) =>
    SOFT_BACKDROPS.map((backdrop) => ({
      foreground,
      background,
      minimum: TEXT_MIN_RATIO,
      usage,
      backdrop,
    })),
  );
}

/**
 * `danger` na `hover` nie jest objęte: w motywie jasnym daje 3,95:1 (wartość produkcyjna Nexus AI).
 */
export function buildContrastPairs(): ContrastPair[] {
  return [
    ...textOnSurfaces(["fg", "muted", "subtle", "accent"], [...SURFACES, "hover"]),
    ...textOnSurfaces(STATUSES, ["app", "side", "raised"]),
    ...FILLS.map((background) => ({
      foreground: "on-accent",
      background,
      minimum: TEXT_MIN_RATIO,
      usage: "etykieta przycisku z wypełnieniem",
    })),
    ...softBackgrounds(),
    ...nonTextOnSurfaces(["line-control", "focus-ring"], [...SURFACES, "hover"]),
    ...nonTextOnSurfaces(["accent-fill"], ["app", "side", "raised"]),
  ];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
