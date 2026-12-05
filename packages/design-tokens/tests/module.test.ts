// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/module.test.ts
// Responsibility:   Implements module.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { buildTokens } from "../src/generator/build.ts";
import { camelCaseKey, formatModule, formatModuleDeclarations } from "../src/generator/module.ts";
import type { TokenSet } from "../src/generator/types.ts";
import { THEMES } from "../src/index.ts";
import { COMPAT_DIR, SOURCE_DIR, tokenSet } from "./support/token-set.ts";

interface TokensModule {
  themeNames: string[];
  core: Record<string, string>;
  themes: Record<string, Record<string, string>>;
  cssVariables: Record<string, string>;
}

describe("moduł JavaScript", () => {
  it("eksportuje wartości rozwiązane i nazwy zmiennych CSS", async () => {
    const directory = await mkdtemp(join(tmpdir(), "design-tokens-"));
    await buildTokens(SOURCE_DIR, directory, COMPAT_DIR);
    const module = (await import(join(directory, "js", "tokens.js"))) as TokensModule;
    expect(module.themeNames).toEqual([...THEMES]);
    expect(module.core["colorPrimary600"]).toBe("#754DF7");
    expect(module.themes["dark"]?.["app"]).toBe("#0D0F17");
    expect(module.themes["amoled"]?.["app"]).toBe("#000000");
    expect(module.cssVariables["app"]).toBe("var(--nx-app)");
  });

  it("deklaruje typy motywu i tokenów wspólnych", async () => {
    const declarations = formatModuleDeclarations(await tokenSet());
    expect(declarations).toContain(
      'export declare const themeNames: readonly ["light", "dark", "amoled"];',
    );
    expect(declarations).toContain("export interface ThemeTokens {");
    expect(declarations).toContain('readonly "accentFill": string;');
  });

  it("zamienia ścieżkę na klucz camelCase", () => {
    expect(camelCaseKey(["space", "0-5"])).toBe("space05");
    expect(camelCaseKey(["text-style", "body-sm"])).toBe("textStyleBodySm");
  });

  it("odrzuca dwa tokeny o tym samym kluczu", () => {
    const token = { type: "color", value: "#000000", reference: "#000000" };
    const duplicated: TokenSet = {
      core: [
        { ...token, path: ["a-b"] },
        { ...token, path: ["a", "b"] },
      ],
      themes: { light: [], dark: [], amoled: [] },
    };
    expect(() => formatModule(duplicated)).toThrow("powtórzony klucz aB");
    expect(() => formatModuleDeclarations(duplicated)).toThrow("powtórzony klucz aB");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
