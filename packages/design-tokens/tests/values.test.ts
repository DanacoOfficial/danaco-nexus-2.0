// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/values.test.ts
// Responsibility:   Implements values.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { toCss } from "../src/generator/values.ts";

const px = (value: number): { value: number; unit: string } => ({ value, unit: "px" });

describe("toCss", () => {
  it.each([
    ["color", "#FF8A5B", "#FF8A5B"],
    ["string", "dashed", "dashed"],
    ["dimension", px(14), "14px"],
    ["dimension", px(0), "0px"],
    ["duration", { value: 80, unit: "ms" }, "80ms"],
    ["number", 1.5, "1.5"],
    ["fontWeight", 600, "600"],
    ["fontFamily", ["Figtree", "Segoe UI", "sans-serif"], 'Figtree, "Segoe UI", sans-serif'],
    ["cubicBezier", [0.2, 0, 0, 1.25], "cubic-bezier(0.2, 0, 0, 1.25)"],
  ])("zapisuje typ %s jako CSS", (type, value, expected) => {
    expect(toCss(type, value, value, false, "token")).toBe(expected);
  });

  it("zapisuje cień z warstwą wewnętrzną", () => {
    const value = [
      {
        color: "#FFFFFF14",
        offsetX: px(0),
        offsetY: px(0),
        blur: px(0),
        spread: px(1),
        inset: true,
      },
      { color: "#00000073", offsetX: px(0), offsetY: px(8), blur: px(32), spread: px(-8) },
    ];
    expect(toCss("shadow", value, value, false, "token")).toBe(
      "inset 0px 0px 0px 1px #FFFFFF14, 0px 8px 32px -8px #00000073",
    );
  });

  it("zapisuje gradient z przystankami w procentach", () => {
    const value = [
      { color: "#FF8A5B", position: 0 },
      { color: "#7B5CFF", position: 0.72 },
    ];
    expect(toCss("gradient", value, value, false, "token")).toBe(
      "linear-gradient(135deg, #FF8A5B 0%, #7B5CFF 72%)",
    );
  });

  it("zapisuje styl tekstu jako skrót font", () => {
    const value = {
      fontFamily: ["Inter", "sans-serif"],
      fontSize: px(14),
      fontWeight: 400,
      lineHeight: 1.5,
      letterSpacing: "0em",
    };
    expect(toCss("typography", value, value, false, "token")).toBe(
      "400 14px/1.5 Inter, sans-serif",
    );
  });

  it("zamienia czyste odwołanie na var() tylko na żądanie", () => {
    expect(toCss("color", "#0D0F17", "{color.neutral.950}", true, "app")).toBe(
      "var(--nx-color-neutral-950)",
    );
    expect(toCss("color", "#0D0F17", "{color.neutral.950}", false, "app")).toBe("#0D0F17");
  });

  it("zachowuje odwołania wewnątrz stylu tekstu, gradientu i cienia", () => {
    const typography = {
      fontFamily: ["Inter"],
      fontSize: px(14),
      fontWeight: 400,
      lineHeight: 1.5,
    };
    const typographyOriginal = {
      fontFamily: "{font.family.ui}",
      fontSize: "{font.size.md}",
      fontWeight: "{font.weight.regular}",
      lineHeight: "{font.line-height.normal}",
    };
    expect(toCss("typography", typography, typographyOriginal, true, "t")).toBe(
      "var(--nx-font-weight-regular) var(--nx-font-size-md)/var(--nx-font-line-height-normal) var(--nx-font-family-ui)",
    );
    expect(
      toCss(
        "gradient",
        [{ color: "#7B5CFF", position: 1 }],
        [{ color: "{color.brand.iris}", position: 1 }],
        true,
        "g",
      ),
    ).toBe("linear-gradient(135deg, var(--nx-color-brand-iris) 100%)");
    expect(
      toCss(
        "shadow",
        [{ color: "#000000", offsetX: px(0), offsetY: px(1), blur: px(2), spread: px(0) }],
        [{ color: "{color.black}" }],
        true,
        "s",
      ),
    ).toBe("0px 1px 2px 0px var(--nx-color-black)");
  });

  it.each([
    ["color", 5],
    ["dimension", "14px"],
    ["duration", 80],
    ["number", "1"],
    ["fontFamily", "Inter"],
    ["cubicBezier", [0, 0, 1]],
    ["shadow", "none"],
    ["shadow", ["none"]],
    ["gradient", {}],
    ["typography", null],
    ["border", {}],
  ])("odrzuca nieprawidłową wartość typu %s", (type, value) => {
    expect(() => toCss(type, value, value, false, "token")).toThrow("token");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
