// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/lit-components.spec.ts
// Responsibility:   Implements lit-components.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, test, type Page } from "@playwright/test";

const OUTPUT_DIR = process.env["SCREENSHOT_DIR"];
const WIDTHS = [360, 1280] as const;
const THEMES = ["light", "dark"] as const;

function collectConsoleErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => {
    errors.push(error.message);
  });
  return errors;
}

async function capture(page: Page, name: string, width: number, theme: string): Promise<void> {
  if (OUTPUT_DIR === undefined) return;
  await page.evaluate(() =>
    Promise.allSettled(
      document
        .getAnimations()
        .filter((animation) => animation.effect?.getComputedTiming().iterations !== Infinity)
        .map((animation) => animation.finished),
    ),
  );
  await page.screenshot({
    path: `${OUTPUT_DIR}/lit-${theme}-${String(width)}-${name}.png`,
    fullPage: name === "page",
  });
}

test("działania główne: okno, panel, menu, powiadomienie, przełączniki, zakładki", async ({
  page,
}) => {
  const errors = collectConsoleErrors(page);
  await page.goto("/lit.html");

  await page.getByRole("button", { name: "Otwórz okno" }).click();
  const dialog = page.getByRole("alertdialog", { name: "Usunąć wiadomość?" });
  await expect(dialog).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();

  await page.getByRole("button", { name: "Otwórz panel" }).click();
  await expect(page.getByRole("dialog", { name: "Szczegóły wiadomości" })).toBeVisible();
  await page.keyboard.press("Escape");

  await page.getByRole("button", { name: "Pokaż powiadomienie" }).click();
  await expect(page.getByText("Zapisano zmiany", { exact: true }).first()).toBeVisible();

  await page.getByRole("button", { name: "Więcej" }).click();
  await expect(page.getByRole("menuitem", { name: "Kopiuj" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("menu")).toBeHidden();

  const notifications = page.getByRole("switch", { name: "Powiadomienia e-mail" });
  await expect(notifications).toHaveAttribute("aria-checked", "true");
  await notifications.click();
  await expect(notifications).toHaveAttribute("aria-checked", "false");

  await page.getByRole("tab", { name: "Nieprzeczytane" }).click();
  await expect(page.getByText("Brak wiadomości")).toBeVisible();

  const password = page.getByRole("textbox", { name: "Hasło" });
  await password.fill("tajne-haslo");
  await expect(password).toHaveAttribute("type", "password");
  await page.getByRole("button", { name: /pokaż hasło/i }).click();
  await expect(password).toHaveAttribute("type", "text");

  expect(errors).toEqual([]);
});

test("natywne pola leżą w drzewie światła i mają atrybuty dla menedżerów haseł", async ({
  page,
}) => {
  await page.goto("/lit.html");
  const email = page.getByRole("textbox", { name: "Adres e-mail" });
  await expect(email).toHaveAttribute("autocomplete", "username");
  const inShadow = await email.evaluate((input) => input.getRootNode() instanceof ShadowRoot);
  expect(inShadow).toBe(false);
});

for (const width of WIDTHS) {
  for (const theme of THEMES) {
    test(`zrzuty elementów Lit ${String(width)} px, motyw ${theme}`, async ({ page }) => {
      test.skip(OUTPUT_DIR === undefined, "Zrzuty powstają tylko po ustawieniu SCREENSHOT_DIR");
      const errors = collectConsoleErrors(page);
      await page.setViewportSize({ width, height: 900 });
      await page.emulateMedia({ colorScheme: theme });
      await page.goto("/lit.html");
      await page.evaluate(() => document.fonts.ready);
      await capture(page, "strona", width, theme);

      await page.getByRole("button", { name: "Otwórz okno" }).click();
      await expect(page.getByRole("alertdialog")).toBeVisible();
      await capture(page, "okno", width, theme);
      await page.keyboard.press("Escape");

      await page.getByRole("button", { name: "Otwórz panel" }).click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await capture(page, "panel", width, theme);
      await page.keyboard.press("Escape");

      await page.getByRole("button", { name: "Więcej" }).click();
      await expect(page.getByRole("menu")).toBeVisible();
      await capture(page, "menu", width, theme);

      expect(errors).toEqual([]);
    });
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
