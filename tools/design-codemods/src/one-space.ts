// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/one-space.ts
// Responsibility:   Implements one-space.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Transform } from "./types.ts";
import { unchanged } from "./types.ts";

/** Pole zawiera numer odstępu Nexus One — klucz skali `@nexus/design-tokens` (te same wartości w pikselach). */
export const ONE_SPACE_KEYS: Readonly<Record<string, string>> = {
  "0": "0",
  "1": "0-5",
  "2": "1",
  "3": "2",
  "4": "3",
  "5": "4",
  "6": "5",
  "7": "6",
  "8": "8",
  "9": "10",
  "10": "12",
  "11": "16",
};

/**
 * Nazwy, które istnieją tylko w nowej skali (klucze od 12 w górę, `0-5`, role). Plik z którąkolwiek z nich
 * był już przenumerowany, a ponowne przekształcenie przesunęłoby odstępy drugi raz: stary klucz 4
 * i nowy klucz 4 to różne wartości.
 */
const NEW_SCALE_MARKER = /(?<![\w-])--nx-space-(?:0-5|1[2-9]|[2-9]\d|\d{3,}|role-[a-z-]+)(?![\w-])/;

const SPACE = /(?<![\w-])--nx-space-(\d+)(?![\w-])/g;

export const renameOneSpace: Transform = (source) => {
  if (NEW_SCALE_MARKER.test(source)) {
    return unchanged(source, [
      "plik zawiera już odstępy nowej skali (--nx-space-0-5, klucze od 12 albo -role-*); pominięty, żeby nie przenumerować ich drugi raz",
    ]);
  }
  let changes = 0;
  const output = source.replace(SPACE, (match: string, key: string) => {
    const target = ONE_SPACE_KEYS[key];
    if (target === undefined || target === key) return match;
    changes += 1;
    return `--nx-space-${target}`;
  });
  return { output, changes, warnings: [] };
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
