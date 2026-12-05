// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-styles/src/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { componentCss, type ComponentStyleName } from "./generated/component-css.ts";

export { componentCss, type ComponentStyleName };

/** Stała zawiera nazwy arkuszy w kolejności kaskady: reguły wspólne i ruch, potem komponenty alfabetycznie. */
export const componentStyleNames = Object.keys(componentCss) as ComponentStyleName[];

/** Skleja wskazane arkusze (domyślnie wszystkie) w jeden tekst CSS. */
export function bundleCss(names: readonly ComponentStyleName[] = componentStyleNames): string {
  return names.map((name) => componentCss[name]).join("\n");
}

/** Funkcja tworzy arkusz do `adoptedStyleSheets` (Lit, cień DOM) albo `document.adoptedStyleSheets`. */
export function createStyleSheet(
  names: readonly ComponentStyleName[] = componentStyleNames,
): CSSStyleSheet {
  const sheet = new CSSStyleSheet();
  sheet.replaceSync(bundleCss(names));
  return sheet;
}

export {
  ariaKeyshortcuts,
  cx,
  describedBy,
  formatClock,
  initialsOf,
  shortcutLabel,
  tokenMs,
  type Shortcut,
} from "./helpers.ts";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
