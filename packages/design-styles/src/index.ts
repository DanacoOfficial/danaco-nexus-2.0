// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { componentCss, type ComponentStyleName } from "./generated/component-css.ts";

export { componentCss, type ComponentStyleName };

/** Nazwy arkuszy w kolejności kaskady: reguły wspólne i ruch, potem komponenty alfabetycznie. */
export const componentStyleNames = Object.keys(componentCss) as ComponentStyleName[];

/** Skleja wskazane arkusze (domyślnie wszystkie) w jeden tekst CSS. */
export function bundleCss(names: readonly ComponentStyleName[] = componentStyleNames): string {
  return names.map((name) => componentCss[name]).join("\n");
}

/** Arkusz do `adoptedStyleSheets` (Lit, cień DOM) albo `document.adoptedStyleSheets`. */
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
