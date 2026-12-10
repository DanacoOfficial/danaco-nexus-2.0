// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/e2e/cloud.spec.ts
// Responsibility:   Implements cloud.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { mockCloud } from "./bff.ts";

async function expectAccessible(page: Page): Promise<void> {
  const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(result.violations.map((violation) => `${violation.id}: ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`)).toEqual([]);
}

function table(page: Page) {
  return page.getByRole("table", { name: "Pliki i foldery" });
}

test("pokazuje folder główny z powłoką, licznikiem miejsca i bez naruszeń dostępności", async ({ page }) => {
  await mockCloud(page);
  await page.goto("/");
  await expect(table(page).getByRole("button", { name: "Dokumenty" })).toBeVisible();
  await expect(table(page).getByRole("link", { name: "raport roczny.pdf" })).toHaveAttribute("href", /inline=true/);
  await expect(page.getByText("240 KB z 5 GB")).toBeVisible();
  await expect(page.getByRole("progressbar", { name: "240 KB z 5 GB" })).toHaveAttribute("aria-valuenow", "0");
  await expect(page.getByRole("link", { name: "Moje pliki" })).toHaveAttribute("aria-current", "page");
  await expectAccessible(page);
});

test("tworzy folder, otwiera go i wraca ścieżką", async ({ page }) => {
  await mockCloud(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Nowy folder" }).click();
  const dialog = page.getByRole("dialog", { name: "Nowy folder" });
  await dialog.getByLabel("Nazwa").fill("Projekty/2026");
  await dialog.getByRole("button", { name: "Utwórz" }).click();
  await expect(dialog.getByText("Nazwa nie może zawierać znaków / ani \\.")).toBeVisible();
  await dialog.getByLabel("Nazwa").fill("Projekty 2026");
  await dialog.getByRole("button", { name: "Utwórz" }).click();
  await expect(dialog).toBeHidden();
  await table(page).getByRole("button", { name: "Projekty 2026" }).click();
  await expect(page).toHaveURL(/#\/files\/Projekty%202026$/);
  await expect(page.getByText("Folder jest pusty")).toBeVisible();
  await page.getByRole("navigation", { name: "Ścieżka folderu" }).getByRole("button", { name: "Moje pliki" }).click();
  await expect(table(page).getByRole("button", { name: "Projekty 2026" })).toBeVisible();
});

test("przesyła plik wybrany w oknie systemowym", async ({ page }) => {
  const state = await mockCloud(page);
  await page.goto("/");
  await page.getByLabel("Wybierz pliki do przesłania").setInputFiles({ name: "notatka.txt", mimeType: "text/plain", buffer: Buffer.from("Treść notatki") });
  await expect(page.getByRole("region", { name: "Przesyłanie plików" }).getByText("Przesłano")).toBeVisible();
  await expect(table(page).getByRole("link", { name: "notatka.txt" })).toBeVisible();
  expect(state.requests).toContain("PUT /api/cloud/v1/files/content");
});

test("przenosi plik do kosza i przywraca go", async ({ page }) => {
  await mockCloud(page);
  await page.goto("/");
  await table(page).getByRole("row", { name: /raport roczny\.pdf/ }).getByRole("checkbox").check();
  await page.getByRole("toolbar", { name: "Działania na plikach" }).getByRole("button", { name: "Usuń" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Przenieś do kosza" }).click();
  await expect(table(page).getByRole("link", { name: "raport roczny.pdf" })).toBeHidden();
  await page.getByRole("link", { name: "Kosz" }).click();
  await expect(page.getByRole("heading", { name: "Kosz" })).toBeVisible();
  const trash = page.getByRole("table", { name: "Elementy w koszu" });
  await expect(trash.getByText("/raport roczny.pdf")).toBeVisible();
  await expectAccessible(page);
  await trash.getByRole("button", { name: "Przywróć" }).click();
  await expect(page.getByText("Kosz jest pusty")).toBeVisible();
  await page.getByRole("link", { name: "Moje pliki" }).click();
  await expect(table(page).getByRole("link", { name: "raport roczny.pdf" })).toBeVisible();
});

test("udostępnia plik linkiem z hasłem", async ({ page }) => {
  await mockCloud(page);
  await page.goto("/");
  await table(page).getByRole("row", { name: /raport roczny\.pdf/ }).getByRole("button", { name: "Udostępnij" }).click();
  const dialog = page.getByRole("dialog", { name: "Udostępnij „raport roczny.pdf”" });
  await expect(dialog.getByText("Ten element nie ma jeszcze linku udostępnienia.")).toBeVisible();
  await dialog.getByLabel("Hasło linku (opcjonalne)").fill("krótkie");
  await dialog.getByRole("button", { name: "Utwórz link" }).click();
  await expect(dialog.getByRole("alert")).toHaveText("Hasło linku musi mieć co najmniej 8 znaków.");
  await dialog.getByLabel("Hasło linku (opcjonalne)").fill("bezpieczne-haslo");
  await dialog.getByRole("button", { name: "Utwórz link" }).click();
  await expect(dialog.getByText("https://cloud.danaco-nexus.pl/s/abc1")).toBeVisible();
  await expect(dialog.getByText("Tylko odczyt · hasło")).toBeVisible();
  await expectAccessible(page);
});

test("pokazuje dane synchronizacji bez naruszeń dostępności", async ({ page }) => {
  await mockCloud(page);
  await page.goto("/#/sync");
  await expect(page.getByRole("heading", { name: "Synchronizacja" })).toBeVisible();
  await expect(page.getByText("https://cloud.danaco-nexus.pl/remote.php/dav/files/jan/")).toBeVisible();
  await expect(page.getByRole("link", { name: "Aplikacja na Androida" })).toHaveAttribute("href", /play\.google\.com/);
  await expectAccessible(page);
});

test("mieści się na ekranie telefonu bez przewijania w poziomie", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await mockCloud(page);
  await page.goto("/");
  await expect(table(page)).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("zapisuje zrzuty widoków do przeglądu wyglądu", async ({ page }, testInfo) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await mockCloud(page);
  for (const [name, width, height] of [["desktop", 1440, 900], ["mobile", 390, 844]] as const) {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(table(page).getByRole("button", { name: "Dokumenty" })).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`files-${name}.png`), fullPage: true });
    await table(page).getByRole("row", { name: /raport roczny\.pdf/ }).getByRole("button", { name: "Udostępnij" }).click();
    await page.screenshot({ path: testInfo.outputPath(`share-${name}.png`) });
    await page.keyboard.press("Escape");
    await page.goto("/#/sync");
    await expect(page.getByRole("heading", { name: "Synchronizacja" })).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`sync-${name}.png`), fullPage: true });
  }
});
// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
