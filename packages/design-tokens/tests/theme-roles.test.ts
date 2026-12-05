// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/theme-roles.test.ts
// Responsibility:   Implements theme-roles.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { THEMES } from "../src/index.ts";
import { cssVariableName } from "../src/generator/types.ts";
import { tokenSet } from "./support/token-set.ts";

describe("role semantyczne w motywach", () => {
  it.each(THEMES)("motyw %s ma dokładnie te same role i typy co motyw light", async (theme) => {
    const set = await tokenSet();
    const describeRoles = (tokens: typeof set.core): string[] =>
      tokens.map((token) => `${cssVariableName(token.path)}:${token.type}`);
    expect(describeRoles(set.themes[theme])).toEqual(describeRoles(set.themes.light));
  });

  it("zawiera kolory ról, elewacje i efekty w każdym motywie", async () => {
    const set = await tokenSet();
    for (const theme of THEMES) {
      const names = set.themes[theme].map((token) => cssVariableName(token.path));
      expect(names).toEqual(
        expect.arrayContaining([
          "--nx-app",
          "--nx-fg",
          "--nx-accent-fill",
          "--nx-elevation-flat",
          "--nx-elevation-modal",
          "--nx-effect-glow-premium",
        ]),
      );
    }
  });

  it("nie powtarza nazw zmiennych między tokenami wspólnymi a rolami motywu", async () => {
    const set = await tokenSet();
    const core = new Set(set.core.map((token) => cssVariableName(token.path)));
    for (const theme of THEMES) {
      const shared = set.themes[theme].filter((token) => core.has(cssVariableName(token.path)));
      expect(shared).toEqual([]);
    }
  });

  it("amoled różni się od dark tylko tłami, które mają być czarne", async () => {
    const set = await tokenSet();
    const changed = set.themes.amoled
      .filter((token, index) => token.value !== set.themes.dark[index]?.value)
      .map((token) => cssVariableName(token.path));
    expect(changed).toEqual(["--nx-app", "--nx-side", "--nx-code", "--nx-scrim", "--nx-glass"]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
