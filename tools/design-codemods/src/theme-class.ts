// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/theme-class.ts
// Responsibility:   Implements theme-class.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Transform } from "./types.ts";

const ROOT_CLASS_CALL =
  /([\w.$]+)\.classList\.(add|remove|toggle)\(\s*(["'])dark\3\s*(?:,\s*([^(),]+?)\s*)?\)/g;

const CSS_CLASS_SELECTOR = /\.dark(?![\w-])/g;

const OTHER_CLASS_USE = /\bclassList\.(?:contains|replace)\(|className\b[^\n]*["'`\s]dark["'`\s]/;

/**
 * Zamienia mechanizm klasy `.dark` na atrybut `data-theme`:
 * selektory `.dark` w arkuszach stylów — `[data-theme="dark"]` oraz wywołania `classList.add|remove|toggle("dark")`
 * na elemencie głównym — `setAttribute` i `removeAttribute`. Pozostałe użycia klasy zgłasza.
 */
const STYLESHEET_EXTENSIONS = [".css", ".scss", ".pcss"];

export const renameThemeClass: Transform = (source, { extension }) => {
  let changes = 0;
  let output = source.replace(
    ROOT_CLASS_CALL,
    (_match: string, target: string, method: string, _quote: string, condition?: string) => {
      changes += 1;
      if (method === "add") return `${target}.setAttribute("data-theme", "dark")`;
      if (method === "remove") return `${target}.setAttribute("data-theme", "light")`;
      return condition === undefined
        ? `${target}.setAttribute("data-theme", ${target}.getAttribute("data-theme") === "dark" ? "light" : "dark")`
        : `${target}.setAttribute("data-theme", ${condition} ? "dark" : "light")`;
    },
  );
  if (STYLESHEET_EXTENSIONS.includes(extension)) {
    output = output.replace(CSS_CLASS_SELECTOR, () => {
      changes += 1;
      return '[data-theme="dark"]';
    });
  }
  const warnings = OTHER_CLASS_USE.test(output)
    ? [
        'odczyt klasy "dark" (classList.contains, replace, className) wymaga ręcznej zmiany na atrybut data-theme',
      ]
    : [];
  return { output, changes, warnings };
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
