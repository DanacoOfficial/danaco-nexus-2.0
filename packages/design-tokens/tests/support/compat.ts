// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/support/compat.ts
// Responsibility:   Implements compat.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { loadCompatLayers, type CompatLayer } from "../../src/generator/compat.ts";
import { COMPAT_DIR } from "./token-set.ts";

const FIXTURES = join(import.meta.dirname, "..", "fixtures");

export function readFixture(name: string): string {
  return readFileSync(join(FIXTURES, name), "utf8");
}

export async function compatLayer(name: string): Promise<CompatLayer> {
  const layer = (await loadCompatLayers(COMPAT_DIR)).find((candidate) => candidate.name === name);
  if (layer === undefined) throw new Error(`Brak warstwy zgodności ${name}`);
  return layer;
}

/** Funkcja zwraca wszystkie nazwy zmiennych zadeklarowanych w arkuszu, bez powtórzeń. */
export function declaredVariables(css: string): string[] {
  const names = [...css.matchAll(/^\s*(--[\w-]+)\s*:/gm)].map((match) => match[1] ?? "");
  return [...new Set(names)];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
