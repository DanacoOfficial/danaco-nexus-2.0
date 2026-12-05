// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/support/css-variables.ts
// Responsibility:   Implements css-variables.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const BLOCK = /([^{}]+)\{([^{}]*)\}/g;
const COMMENT = /\/\*[\s\S]*?\*\//g;
const DECLARATION = /^\s*(--[\w-]+)\s*:\s*(.+?);\s*$/gm;
const REFERENCE = /var\((--[\w-]+)\)/g;

export type Variables = ReadonlyMap<string, string>;

/** Zmienne CSS z bloków o danym selektorze; kolejne bloki o tym samym selektorze są scalane. */
export function variablesOf(css: string, selector: string): Map<string, string> {
  const variables = new Map<string, string>();
  for (const block of css.replace(COMMENT, "").matchAll(BLOCK)) {
    if (block[1]?.trim() !== selector) continue;
    for (const declaration of (block[2] ?? "").matchAll(DECLARATION)) {
      if (declaration[1] !== undefined && declaration[2] !== undefined) {
        variables.set(declaration[1], declaration[2]);
      }
    }
  }
  return variables;
}

/** Zamienia `var(--nazwa)` na wartość, rekurencyjnie; błąd przy braku zmiennej lub pętli. */
export function resolveVariable(name: string, variables: Variables, trail: string[] = []): string {
  const value = variables.get(name);
  if (value === undefined) throw new Error(`Brak zmiennej ${name}`);
  if (trail.includes(name)) throw new Error(`Pętla odwołań: ${[...trail, name].join(" > ")}`);
  return value.replace(REFERENCE, (_match: string, reference: string) =>
    resolveVariable(reference, variables, [...trail, name]),
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
