import { describe, expect, it } from "vitest";
import { THEMES, isTheme } from "../src/index.js";

describe("isTheme", () => {
  it.each(THEMES)("przyjmuje motyw %s", (theme) => {
    expect(isTheme(theme)).toBe(true);
  });

  it.each(["sepia", "", 3, null, undefined])("odrzuca wartość %s", (value) => {
    expect(isTheme(value)).toBe(false);
  });
});
