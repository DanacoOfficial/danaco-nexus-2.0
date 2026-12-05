// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/rename-variables.ts
// Responsibility:   Implements rename-variables.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Transform, TransformResult } from "./types.ts";

export type VariableAliases = Readonly<Record<string, string>>;

const REFERENCE = /var\(\s*(--[\w-]+)/g;
const DECLARATION_OR_REFERENCE = /(?<![\w-])(--[\w-]+)(?![\w-])/g;

function replaceWith(
  source: string,
  pattern: RegExp,
  aliases: VariableAliases,
  format: (match: string, name: string, target: string) => string,
): TransformResult {
  let changes = 0;
  const output = source.replace(pattern, (match: string, name: string) => {
    const target = Object.hasOwn(aliases, name) ? aliases[name] : undefined;
    if (target === undefined) return match;
    changes += 1;
    return format(match, name, target);
  });
  return { output, changes, warnings: [] };
}

/**
 * Zamienia stare nazwy zmiennych CSS na `--nx-*`. Domyślnie tylko w odwołaniach `var(--…)`:
 * deklaracje starych zmiennych zostają, bo należą do arkuszy tokenów, które się usuwa, oraz do
 * bloków `@theme` Tailwinda, w których `--color-*` jest nazwą narzędzia, a nie zmienną aplikacji.
 */
export function createRenameVariables(aliases: VariableAliases): Transform {
  return (source, { declarations }) =>
    declarations
      ? replaceWith(source, DECLARATION_OR_REFERENCE, aliases, (_match, _name, target) => target)
      : replaceWith(source, REFERENCE, aliases, (match, name, target) =>
          match.replace(name, target),
        );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
