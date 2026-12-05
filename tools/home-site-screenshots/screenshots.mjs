// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-screenshots/screenshots.mjs
// Responsibility:   Implements screenshots.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { mkdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { chromium } from "playwright";
import { serve } from "../home-site-checks/release/serve.mjs";

/**
 * Zrzuty ekranów (rozstrzygnięcie „Działa i wygląda”): wskazane strony w szerokościach 360 i 1280 px, w motywie jasnym i ciemnym,
 * z przejściem głównych działań (menu na telefonie, przełącznik motywu, pytanie). Błąd konsoli kończy proces kodem 1.
 * Użycie: node tools/home-site-screenshots/screenshots.mjs <katalog wariantu> <katalog wyników> [ścieżki...]
 */
const [dist, output, ...requested] = process.argv.slice(2);
const paths = requested.length ? requested : ["/", "/nexus-home", "/apps", "/apps/mail", "/contact", "/nie-ma-takiej-strony"];
const VIEWPORTS = [{ name: "360", width: 360, height: 800 }, { name: "1280", width: 1280, height: 800 }];
const fileName = (path, viewport, scheme) => `${path === "/" ? "main" : path.slice(1).replace(/\//g, "-")}-${viewport}-${scheme}.png`;

mkdirSync(resolve(output), { recursive: true });
const server = await serve(resolve(dist));
const browser = await chromium.launch({ args: ["--no-sandbox"] });
const problems = [];

async function interact(page, viewport) {
  const menu = page.locator("[data-menu-toggle]");
  if (viewport.width < 768 && (await menu.isVisible())) {
    await menu.click();
    await page.locator("#mobile-menu").waitFor({ state: "visible" });
    await menu.click();
  }
  const question = page.locator("details summary").first();
  if (await question.count()) await question.click();
  await page.locator('[data-theme-mode="light"]').click();
  await page.locator('[data-theme-mode="dark"]').click();
}

for (const scheme of ["dark", "light"]) {
  for (const viewport of VIEWPORTS) {
    const context = await browser.newContext({ viewport, colorScheme: scheme });
    await context.addInitScript((mode) => localStorage.setItem("nexus-theme", mode), scheme);
    for (const path of paths) {
      const page = await context.newPage();
      // Odpowiedź 404 samej strony błędu nie jest błędem konsoli.
      page.on("console", (message) => { if (["error", "warning"].includes(message.type()) && message.location().url !== page.url()) problems.push(`${path} (${scheme}, ${viewport.name}): ${message.text()}`); });
      page.on("pageerror", (error) => problems.push(`${path}: ${error.message}`));
      await page.goto(`${server.url}${path}`, { waitUntil: "networkidle" });
      if (path === "/") await interact(page, viewport);
      await page.evaluate((mode) => { localStorage.setItem("nexus-theme", mode); }, scheme);
      await page.reload({ waitUntil: "networkidle" });
      await page.evaluate(() => scrollTo(0, 0));
      await page.screenshot({ path: join(output, fileName(path, viewport.name, scheme)), fullPage: true });
      await page.close();
    }
    await context.close();
  }
}
await browser.close();
server.close();
if (problems.length) {
  problems.forEach((problem) => console.error(`screenshots: ${problem}`));
  process.exit(1);
}
console.log(`screenshots: ${paths.length * VIEWPORTS.length * 2} zrzutów w ${output}, 0 błędów konsoli`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
