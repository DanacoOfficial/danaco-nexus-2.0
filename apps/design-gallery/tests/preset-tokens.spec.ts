// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/preset-tokens.spec.ts
// Responsibility:   Implements preset-tokens.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, test as base, type Page } from "@playwright/test";

const THEMES = ["light", "dark", "amoled"] as const;

const LIGHT_APP = "rgb(249, 250, 254)";
const AMOLED_APP = "rgb(0, 0, 0)";

interface SampleStyles {
  background: string;
  color: string;
  radius: string;
  padding: string;
}

async function setTheme(page: Page, theme: (typeof THEMES)[number]): Promise<void> {
  await page.selectOption("#theme-select", theme);
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
}

/** Funkcja zwraca wartość odczytaną z klas presetu oraz wartość oczekiwaną z tokenów `--nx-*` na tej samej stronie. */
async function readSample(page: Page): Promise<{ actual: SampleStyles; expected: SampleStyles }> {
  return page
    .locator("#sample-card")
    .evaluate((card): { actual: SampleStyles; expected: SampleStyles } => {
      const resolve = (property: string, value: string): string => {
        const probe = document.createElement("div");
        probe.style.setProperty(property, value);
        document.body.append(probe);
        const resolved = getComputedStyle(probe).getPropertyValue(property);
        probe.remove();
        return resolved;
      };
      const style = getComputedStyle(card);
      return {
        actual: {
          background: style.backgroundColor,
          color: style.color,
          radius: style.borderTopLeftRadius,
          padding: style.paddingTop,
        },
        expected: {
          background: resolve("background-color", "var(--nx-app)"),
          color: resolve("color", "var(--nx-fg)"),
          radius: resolve("border-top-left-radius", "var(--nx-radius-md)"),
          padding: resolve("padding-top", "var(--nx-space-4)"),
        },
      };
    });
}

const test = base.extend<{ consoleErrors: string[] }>({
  consoleErrors: [
    async ({ page }, use) => {
      const errors: string[] = [];
      page.on("console", (message) => {
        if (message.type() === "error") errors.push(message.text());
      });
      page.on("pageerror", (error) => errors.push(error.message));
      await page.goto("/");
      await page.evaluate(() => document.fonts.ready);
      await use(errors);
      expect(errors).toEqual([]);
    },
    { auto: true },
  ],
});

for (const theme of THEMES) {
  test(`klasy bg-app text-fg rounded-md p-4 dają wartości --nx-* w motywie ${theme}`, async ({
    page,
  }) => {
    await setTheme(page, theme);
    const { actual, expected } = await readSample(page);
    expect(actual).toEqual(expected);
    expect(actual.radius).toBe("10px");
    expect(actual.padding).toBe("16px");
    if (theme === "light") expect(actual.background).toBe(LIGHT_APP);
    if (theme === "amoled") expect(actual.background).toBe(AMOLED_APP);
  });
}

test("motyw ciemny i jasny dają różne tło i kolor tekstu", async ({ page }) => {
  await setTheme(page, "light");
  const light = (await readSample(page)).actual;
  await setTheme(page, "dark");
  const dark = (await readSample(page)).actual;
  expect(dark.background).not.toBe(light.background);
  expect(dark.color).not.toBe(light.color);
});

test("bez ustawionego motywu strona podąża za preferencją systemu", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  const dark = (await readSample(page)).actual;
  await page.emulateMedia({ colorScheme: "light" });
  const light = (await readSample(page)).actual;
  expect(light.background).toBe(LIGHT_APP);
  expect(dark.background).not.toBe(light.background);
});

test("punkty przerwania presetu zmieniają układ przy 640 px", async ({ page }) => {
  await page.setViewportSize({ width: 639, height: 800 });
  const narrow = await page
    .locator("section[aria-label='Role kolorów']")
    .evaluate((element) => getComputedStyle(element).gridTemplateColumns.split(" ").length);
  await page.setViewportSize({ width: 640, height: 800 });
  const wide = await page
    .locator("section[aria-label='Role kolorów']")
    .evaluate((element) => getComputedStyle(element).gridTemplateColumns.split(" ").length);
  expect(narrow).toBe(1);
  expect(wide).toBe(2);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
