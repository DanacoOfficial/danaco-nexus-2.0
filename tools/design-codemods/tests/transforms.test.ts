// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/tests/transforms.test.ts
// Responsibility:   Implements transforms.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { CODEMODS } from "../src/codemods.ts";
import { ONE_SPACE_KEYS, renameOneSpace } from "../src/one-space.ts";
import { createRenameVariables } from "../src/rename-variables.ts";
import { renameThemeClass } from "../src/theme-class.ts";

const css = { declarations: false, extension: ".css" };
const cssWithDeclarations = { declarations: true, extension: ".css" };
const script = { declarations: false, extension: ".ts" };

describe("createRenameVariables", () => {
  const rename = createRenameVariables({ "--fg": "--nx-fg", "--space-4": "--nx-space-3" });

  it("zamienia odwołania var(--…) i zostawia deklaracje", () => {
    const result = rename("a { --fg: red; color: var(--fg); margin: var( --space-4 , 0); }", css);
    expect(result.output).toBe(
      "a { --fg: red; color: var(--nx-fg); margin: var( --nx-space-3 , 0); }",
    );
    expect(result.changes).toBe(2);
  });

  it("z opcją deklaracji zamienia też deklaracje, ale nie nazwy o wspólnym początku", () => {
    const result = rename(
      "a { --fg: 1; --fg-muted: 2; --my-fg: 3; color: var(--fg); }",
      cssWithDeclarations,
    );
    expect(result.output).toBe("a { --nx-fg: 1; --fg-muted: 2; --my-fg: 3; color: var(--nx-fg); }");
    expect(result.changes).toBe(2);
  });

  it("nie zmienia nazw spoza mapy ani nazw odziedziczonych z prototypu obiektu", () => {
    const source = "a { color: var(--unknown); b: var(--constructor); c: var(--toString); }";
    expect(rename(source, css)).toEqual({ output: source, changes: 0, warnings: [] });
  });
});

describe("renameOneSpace", () => {
  it("przenumerowuje odstępy według skali", () => {
    const result = renameOneSpace(
      "a { margin: var(--nx-space-4) var(--nx-space-9); padding: var(--nx-space-1) }",
      css,
    );
    expect(result.output).toBe(
      "a { margin: var(--nx-space-3) var(--nx-space-10); padding: var(--nx-space-0-5) }",
    );
    expect(result.changes).toBe(3);
  });

  it("nie zmienia kluczy, które się nie przesuwają, i nie dopasowuje nazw o dłuższym ciągu", () => {
    const source =
      "a { margin: var(--nx-space-0) var(--nx-space-0-5x); b: var(--other--nx-space-4) }";
    expect(renameOneSpace(source, css).changes).toBe(0);
  });

  it.each(["--nx-space-0-5", "--nx-space-12", "--nx-space-100", "--nx-space-role-card"])(
    "pomija plik już przenumerowany (%s), żeby nie przesunąć odstępów drugi raz",
    (marker) => {
      const source = `a { margin: var(--nx-space-4); padding: var(${marker}); }`;
      const result = renameOneSpace(source, css);
      expect(result.output).toBe(source);
      expect(result.changes).toBe(0);
      expect(result.warnings).toHaveLength(1);
    },
  );

  it("tablica kluczy obejmuje numery 0-11", () => {
    expect(Object.keys(ONE_SPACE_KEYS)).toEqual(
      Array.from({ length: 12 }, (_, index) => String(index)),
    );
  });
});

describe("renameThemeClass", () => {
  it("zamienia selektor .dark w arkuszu stylów", () => {
    const result = renameThemeClass(
      ".dark body { color: white } .dark-mode { color: red } a.dark .x {}",
      css,
    );
    expect(result.output).toBe(
      '[data-theme="dark"] body { color: white } .dark-mode { color: red } a[data-theme="dark"] .x {}',
    );
    expect(result.changes).toBe(2);
  });

  it("nie zmienia selektora .dark w plikach skryptów", () => {
    const result = renameThemeClass('const selector = ".dark body";', script);
    expect(result.changes).toBe(0);
  });

  it("zamienia add i remove na setAttribute", () => {
    const result = renameThemeClass(
      "document.documentElement.classList.add(\"dark\");\ndocument.documentElement.classList.remove('dark');",
      script,
    );
    expect(result.output).toBe(
      'document.documentElement.setAttribute("data-theme", "dark");\ndocument.documentElement.setAttribute("data-theme", "light");',
    );
    expect(result.changes).toBe(2);
  });

  it("zamienia toggle bez warunku i z warunkiem", () => {
    const plain = renameThemeClass('root.classList.toggle("dark");', script);
    expect(plain.output).toBe(
      'root.setAttribute("data-theme", root.getAttribute("data-theme") === "dark" ? "light" : "dark");',
    );
    const forced = renameThemeClass('root.classList.toggle("dark", isDark);', script);
    expect(forced.output).toBe('root.setAttribute("data-theme", isDark ? "dark" : "light");');
  });

  it("zgłasza odczyty klasy, których nie umie przekształcić", () => {
    const result = renameThemeClass('if (root.classList.contains("dark")) {}', script);
    expect(result.changes).toBe(0);
    expect(result.warnings).toHaveLength(1);
    expect(renameThemeClass('el.className = "box dark";', script).warnings).toHaveLength(1);
  });

  it("nie zgłasza uwag dla czystego kodu", () => {
    expect(renameThemeClass("const a = 1;", script).warnings).toEqual([]);
  });
});

describe("CODEMODS", () => {
  it("udostępnia cztery codemody z opisami", () => {
    expect(Object.keys(CODEMODS).sort()).toEqual([
      "nexus-ai-vars",
      "nexus-mail-vars",
      "nexus-one-space",
      "theme-class",
    ]);
    for (const codemod of Object.values(CODEMODS)) expect(codemod.description).not.toBe("");
  });

  it("nexus-ai-vars i nexus-mail-vars używają map z pakietu tokenów", () => {
    const ai = CODEMODS["nexus-ai-vars"]?.transform("a { color: var(--accent); }", css);
    expect(ai?.output).toBe("a { color: var(--nx-accent); }");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
