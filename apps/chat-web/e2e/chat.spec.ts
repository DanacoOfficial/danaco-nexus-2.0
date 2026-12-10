// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/e2e/chat.spec.ts
// Responsibility:   Tests the chat application end to end.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { DIRECT_ID, GROUP_ID, JAN, REQUEST_ID, message, mockChat } from "./bff.ts";

async function expectAccessible(page: Page): Promise<void> {
  const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(result.violations.map((violation) => `${violation.id}: ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`)).toEqual([]);
}

function horizontalOverflow(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
}

function list(page: Page) {
  return page.getByRole("list", { name: "Rozmowy" });
}

function thread(page: Page) {
  return page.getByRole("region", { name: /^Rozmowa: / });
}

test("pokazuje listę rozmów z powłoką, połączeniem i bez naruszeń dostępności", async ({ page }) => {
  await mockChat(page);
  await page.goto("/");
  await expect(list(page).getByRole("link")).toHaveCount(3);
  await expect(list(page).getByRole("link").first()).toContainText("Marta Zielińska");
  await expect(list(page).getByText("Prośba o rozmowę")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Wybierz rozmowę" })).toBeVisible();
  await expect(page.locator(".connection-banner")).toBeHidden();
  await expectAccessible(page);
});

test("otwiera rozmowę, oznacza ją jako przeczytaną i wysyła wiadomość", async ({ page }) => {
  const state = await mockChat(page);
  await page.goto("/");
  await list(page).getByRole("link", { name: /Marta Zielińska/ }).click();
  await expect(page).toHaveURL(new RegExp(`#/c/${DIRECT_ID}$`));
  await expect(thread(page).getByText(/Tak, o co chodzi\?/)).toBeVisible();
  await expect.poll(() => state.requests).toContain(`POST /conversations/${DIRECT_ID}/read`);
  await expect(list(page).locator(".conversation-list-unread")).toHaveCount(1);
  const field = thread(page).getByRole("textbox", { name: "Wiadomość" });
  await field.fill("Chcę omówić harmonogram.");
  await field.press("Enter");
  await expect(thread(page).getByText("Chcę omówić harmonogram.")).toBeVisible();
  await expect(field).toHaveValue("");
  await expectAccessible(page);
});

test("pokazuje wiadomość i pisanie z brokera na żywo", async ({ page }) => {
  const state = await mockChat(page);
  await page.goto(`/#/c/${DIRECT_ID}`);
  await expect(thread(page).getByText(/Tak, o co chodzi\?/)).toBeVisible();
  await expect.poll(() => state.socket !== undefined).toBe(true);
  state.frame({ type: "typing", data: { conversation_id: DIRECT_ID, state: "started", user_id: JAN } });
  await expect(page.locator(".thread-header-subtitle")).toHaveText("Marta Zielińska pisze…");
  state.event("message.sent", DIRECT_ID, { ...message(DIRECT_ID, 3, JAN, "Wysyłam plan na jutro.", 40), created_at: new Date().toISOString() });
  await expect(thread(page).getByText("Wysyłam plan na jutro.")).toBeVisible();
  state.event("message.sent", GROUP_ID, { ...message(GROUP_ID, 2, JAN, "Nowa wiadomość w grupie.", 41), created_at: new Date().toISOString() });
  await expect(list(page).getByRole("link").first()).toContainText("Zespół projektu");
  await expect(list(page).getByRole("link").first()).toContainText("Nieprzeczytane: 1");
});

test("zakłada rozmowę po adresie konta i zgłasza nieznany adres", async ({ page }) => {
  await mockChat(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Nowa rozmowa" }).first().click();
  const dialog = page.getByRole("dialog", { name: "Nowa rozmowa" });
  const address = dialog.getByLabel("Adres osoby");
  await address.fill("nikt@nexus.mail.pl");
  await address.press("Enter");
  await expect(dialog.getByText("Nie ma konta Nexus o tym adresie.")).toBeVisible();
  await address.fill("adam@nexus.mail.pl");
  await dialog.getByRole("button", { name: "Dodaj" }).click();
  await expect(dialog.getByText("Adam Nowicki")).toBeVisible();
  await dialog.getByRole("button", { name: "Rozpocznij rozmowę" }).click();
  await expect(dialog).toBeHidden();
  await expect(page.locator(".thread-header-title")).toHaveText("Adam Nowicki");
  await expect(thread(page).getByText("Nie ma jeszcze wiadomości. Napisz pierwszą.")).toBeVisible();
});

test("przyjmuje prośbę o rozmowę i odblokowuje pole wiadomości", async ({ page }) => {
  await mockChat(page);
  await page.goto(`/#/c/${REQUEST_ID}`);
  const banner = page.getByRole("region", { name: /chce z Tobą rozmawiać/ });
  await expect(banner).toBeVisible();
  await expect(page.getByText("Zaakceptuj prośbę, aby odpowiedzieć.")).toBeVisible();
  await expectAccessible(page);
  await banner.getByRole("button", { name: "Przyjmij" }).click();
  await expect(banner).toBeHidden();
  await expect(thread(page).getByRole("textbox", { name: "Wiadomość" })).toBeEnabled();
});

test("zmienia nazwę grupy i pokazuje członków", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await mockChat(page);
  await page.goto(`/#/c/${GROUP_ID}`);
  await expect(page.locator(".thread-header-title")).toHaveText("Zespół projektu");
  await page.getByRole("button", { name: "Działania rozmowy" }).click();
  await page.getByRole("menuitem", { name: "Zmień nazwę" }).click();
  const dialog = page.getByRole("dialog", { name: "Zmień nazwę grupy" });
  await dialog.getByLabel("Nazwa grupy").fill("Zespół wdrożenia");
  await dialog.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.locator(".thread-header-title")).toHaveText("Zespół wdrożenia");
  await page.getByRole("button", { name: "Działania rozmowy" }).click();
  await page.getByRole("menuitem", { name: "Członkowie" }).click();
  const sheet = page.getByRole("dialog", { name: "Członkowie (4)" });
  await expect(sheet.getByText("Właściciel grupy")).toBeVisible();
  await expectAccessible(page);
});

test("zapisuje ustawienia prywatności i odblokowuje osobę", async ({ page }) => {
  const state = await mockChat(page);
  state.blocks = [{ user_id: JAN, created_at: "2026-12-01T10:00:00Z" }];
  await page.goto("/#/settings");
  await expect(page.getByRole("heading", { name: "Ustawienia czatu" })).toBeVisible();
  await page.getByRole("switch", { name: "Potwierdzenia odczytu" }).click();
  await expect(page.getByRole("switch", { name: "Potwierdzenia odczytu" })).toHaveAttribute("aria-checked", "false");
  expect(state.settings["read_receipts"]).toBe(false);
  await page.getByRole("button", { name: "Odblokuj" }).click();
  await expect(page.getByText("Nie zablokowano nikogo.")).toBeVisible();
  await expectAccessible(page);
});

test("na telefonie pokazuje listę albo rozmowę bez przewijania w poziomie", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await mockChat(page);
  await page.goto("/");
  await expect(list(page)).toBeVisible();
  await list(page).getByRole("link", { name: /Marta Zielińska/ }).click();
  await expect(thread(page)).toBeVisible();
  await expect(list(page)).toBeHidden();
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  await page.getByRole("link", { name: "Wróć do listy rozmów" }).click();
  await expect(list(page)).toBeVisible();
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  await page.goto("/#/settings");
  await expect(page.getByRole("heading", { name: "Ustawienia czatu" })).toBeVisible();
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  await page.getByRole("link", { name: "Rozmowy" }).click();
  await expect(list(page)).toBeVisible();
});

test("trzyma pole wiadomości na dole ekranu bez przewijania strony", async ({ page }) => {
  await mockChat(page);
  await page.goto(`/#/c/${DIRECT_ID}`);
  const field = thread(page).getByRole("textbox", { name: "Wiadomość" });
  await expect(field).toBeVisible();
  const box = await field.boundingBox();
  const viewport = page.viewportSize();
  expect(box !== null && viewport !== null && box.y + box.height > viewport.height - 120).toBe(true);
  expect(box !== null && viewport !== null && box.y + box.height <= viewport.height).toBe(true);
  const scroll = await page.evaluate(() => document.documentElement.scrollHeight - document.documentElement.clientHeight);
  expect(scroll).toBeLessThanOrEqual(0);
});

test("zapisuje zrzuty widoków do przeglądu wyglądu", async ({ page }, testInfo) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await mockChat(page);
  for (const [name, width, height] of [["desktop", 1440, 900], ["mobile", 390, 844]] as const) {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(list(page)).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`inbox-${name}.png`), fullPage: true });
    await page.goto(`/#/c/${DIRECT_ID}`);
    await expect(thread(page).getByText(/Tak, o co chodzi\?/)).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`thread-${name}.png`) });
    await page.goto(`/#/c/${REQUEST_ID}`);
    await expect(page.getByRole("button", { name: "Przyjmij" })).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`request-${name}.png`) });
    await page.goto("/#/settings");
    await expect(page.getByRole("heading", { name: "Ustawienia czatu" })).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`settings-${name}.png`), fullPage: true });
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
