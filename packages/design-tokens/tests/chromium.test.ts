// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/chromium.test.ts
// Responsibility:   Implements chromium.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { formatChromiumHeader } from "../src/generator/chromium.ts";
import type { ResolvedToken, TokenSet } from "../src/generator/types.ts";
import { tokenSet } from "./support/token-set.ts";

function color(name: string, value: string): ResolvedToken {
  return { path: [name], type: "color", value, reference: value };
}

function setWith(light: ResolvedToken[], dark: ResolvedToken[] = light): TokenSet {
  return { core: [], themes: { light, dark, amoled: dark } };
}

describe("nagłówek Chromium", () => {
  it("zapisuje kolory każdego motywu jako SkColorSetARGB z alfą", async () => {
    const header = formatChromiumHeader(await tokenSet());
    expect(header).toContain("SkColor line_control;");
    expect(header).toContain("inline constexpr ThemeColors kAmoledTheme = {");
    expect(header).toContain(".glass = SkColorSetARGB(0xB8, 0x00, 0x00, 0x00),");
    expect(header).toContain(".app = SkColorSetARGB(0xFF, 0x0D, 0x0F, 0x17),");
  });

  it("pomija tokeny inne niż kolory", () => {
    const header = formatChromiumHeader(
      setWith([color("app", "#000000"), { ...color("elevation", "0px"), type: "shadow" }]),
    );
    expect(header).not.toContain("elevation");
  });

  it("odrzuca kolor w nieobsługiwanym zapisie", () => {
    expect(() => formatChromiumHeader(setWith([color("app", "rgb(0 0 0)")]))).toThrow("#rrggbb");
  });

  it("odrzuca motyw o innym zestawie kolorów", () => {
    const set = setWith([color("app", "#000000")], [color("fg", "#FFFFFF")]);
    expect(() => formatChromiumHeader(set)).toThrow("inny zestaw kolorów");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
