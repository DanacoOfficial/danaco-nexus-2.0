// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/e2e/agent.spec.ts
// Responsibility:   Implements agent.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { REPORT_ID, TRIP_ID, mockAgent } from "./bff.ts";

async function expectAccessible(page: Page): Promise<void> {
  const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(result.violations.map((violation) => `${violation.id}: ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`)).toEqual([]);
}

function horizontalOverflow(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
}

function conversations(page: Page) {
  return page.getByRole("region", { name: "Agent" });
}

function thread(page: Page, title: string) {
  return page.getByRole("region", { name: title });
}

test("pokazuje rozmowy z powłoką Nexusa i bez naruszeń dostępności", async ({ page }) => {
  await mockAgent(page);
  await page.goto("/");
  await expect(conversations(page).getByRole("link")).toHaveCount(2);
  await expect(conversations(page).getByRole("link").first()).toContainText("Wyjazd do Krakowa");
  await expect(page.getByRole("heading", { name: "Wybierz rozmowę albo zacznij nową" })).toBeVisible();
  await expect(page.getByRole("banner", { name: "Nexus" })).toContainText("Nexus Agent");
  await expectAccessible(page);
});

test("otwiera rozmowę, wysyła polecenie i pokazuje odpowiedź ze strumienia z narzędziami", async ({ page }) => {
  const state = await mockAgent(page);
  await page.goto("/");
  await conversations(page).getByRole("link", { name: /Wyjazd do Krakowa/ }).click();
  const view = thread(page, "Wyjazd do Krakowa");
  await expect(view.getByText(/Kopalnia Soli w Wieliczce/)).toBeVisible();
  await view.getByRole("textbox", { name: "Polecenie dla agenta" }).fill("Znajdź hotele blisko Rynku do 450 zł");
  await view.getByRole("textbox", { name: "Polecenie dla agenta" }).press("Enter");
  await expect(view.getByText("Znalazłem trzy hotele w pobliżu Rynku w cenie do 450 zł za noc.")).toBeVisible();
  const actions = view.getByRole("list", { name: "Działania agenta" });
  await expect(actions).toContainText("Wyszukiwanie w sieci");
  await expect(actions).toContainText("12 ofert, 3 spełniają warunki");
  expect(state.requests).toContain("POST /runs");
  expect(state.requests.some((request) => request.startsWith("GET /runs/") && request.endsWith("/events"))).toBe(true);
  await expect(view.getByRole("textbox", { name: "Polecenie dla agenta" })).toHaveValue("");
  await expectAccessible(page);
});

test("w pustej rozmowie wysyła przykładowe zadanie jednym kliknięciem", async ({ page }) => {
  const state = await mockAgent(page);
  await page.goto(`/#/c/${REPORT_ID}`);
  const tasks = page.getByRole("list", { name: "Przykładowe zadania" });
  await expect(page.getByRole("heading", { name: "Co agent ma zrobić?" })).toBeVisible();
  await tasks.getByRole("button", { name: /Zaplanuj wyjazd/ }).click();
  await expect(page.getByText("Znalazłem trzy hotele w pobliżu Rynku w cenie do 450 zł za noc.")).toBeVisible();
  await expect(tasks).toBeHidden();
  expect(state.history[REPORT_ID]?.[0]?.["text"]).toContain("Gdańska");
  await expectAccessible(page);
});

test("tworzy nową rozmowę, zmienia jej nazwę i ją usuwa", async ({ page }) => {
  await mockAgent(page);
  await page.goto("/");
  await conversations(page).getByRole("button", { name: "Nowa rozmowa" }).click();
  const fresh = thread(page, "Nowa rozmowa");
  await expect(fresh).toBeVisible();
  await fresh.getByRole("button", { name: "Działania rozmowy" }).click();
  await page.getByRole("menuitem", { name: "Zmień nazwę" }).click();
  await page.getByRole("textbox", { name: "Nazwa" }).fill("Oferta dla klienta");
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(conversations(page).getByRole("link", { name: /Oferta dla klienta/ })).toBeVisible();
  await page.getByRole("button", { name: "Działania rozmowy" }).click();
  await page.getByRole("menuitem", { name: "Usuń rozmowę" }).click();
  await page.getByRole("button", { name: "Usuń" }).click();
  await expect(conversations(page).getByRole("link")).toHaveCount(2);
  await expect(page.getByRole("heading", { name: "Wybierz rozmowę albo zacznij nową" })).toBeVisible();
});

test("na telefonie pokazuje listę albo rozmowę bez przewijania w poziomie", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await mockAgent(page);
  await page.goto("/");
  await expect(conversations(page)).toBeVisible();
  await conversations(page).getByRole("link", { name: /Wyjazd do Krakowa/ }).click();
  await expect(thread(page, "Wyjazd do Krakowa")).toBeVisible();
  await expect(conversations(page)).toBeHidden();
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  await page.getByRole("link", { name: "Rozmowy" }).click();
  await expect(conversations(page)).toBeVisible();
  expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
});

test("trzyma pole polecenia na dole ekranu bez przewijania strony", async ({ page }) => {
  await mockAgent(page);
  await page.goto(`/#/c/${TRIP_ID}`);
  const field = page.getByRole("textbox", { name: "Polecenie dla agenta" });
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
  for (const [name, width, height] of [["desktop", 1440, 900], ["mobile", 390, 844]] as const) {
    await mockAgent(page);
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(conversations(page)).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`home-${name}.png`), fullPage: true });
    await page.goto(`/#/c/${TRIP_ID}`);
    await expect(page.getByText(/Kopalnia Soli w Wieliczce/)).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`thread-${name}.png`) });
    await page.goto(`/#/c/${REPORT_ID}`);
    await expect(page.getByRole("textbox", { name: "Polecenie dla agenta" })).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`empty-thread-${name}.png`) });
    await page.getByRole("textbox", { name: "Polecenie dla agenta" }).fill("Znajdź hotele blisko Rynku do 450 zł");
    await page.getByRole("textbox", { name: "Polecenie dla agenta" }).press("Enter");
    await expect(page.getByText("Znalazłem trzy hotele w pobliżu Rynku w cenie do 450 zł za noc.")).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`answer-${name}.png`) });
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
