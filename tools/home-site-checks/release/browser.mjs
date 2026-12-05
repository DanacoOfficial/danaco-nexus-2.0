// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/release/browser.mjs
// Responsibility:   Implements browser.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import AxeBuilder from "@axe-core/playwright";
import { chromium } from "playwright";

const AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const AXE_VIEWPORTS = [{ width: 1440, height: 900 }, { width: 390, height: 844 }];
const OVERFLOW_WIDTHS = [320, 360, 390];
const MIN_TARGET_PX = 24;

async function withPage(browser, viewport, url, action, scheme = "dark") {
  const context = await browser.newContext({ viewport, colorScheme: scheme });
  await context.addInitScript((mode) => localStorage.setItem("nexus-theme", mode), scheme);
  const page = await context.newPage();
  try {
    await page.goto(url, { waitUntil: "networkidle" });
    return await action(page);
  } finally {
    await context.close();
  }
}

async function axeErrors(browser, baseUrl, path) {
  const errors = [];
  for (const scheme of ["dark", "light"]) {
    for (const viewport of AXE_VIEWPORTS) {
      const violations = await withPage(browser, viewport, `${baseUrl}${path}`, async (page) => (await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze()).violations, scheme);
      errors.push(...violations.map((item) => `${path} (${scheme}, ${viewport.width}px): axe ${item.id}, elementów ${item.nodes.length}`));
    }
  }
  return errors;
}

async function overflowErrors(browser, baseUrl, path) {
  const errors = [];
  for (const width of OVERFLOW_WIDTHS) {
    const wide = await withPage(browser, { width, height: 800 }, `${baseUrl}${path}`, (page) => page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth));
    if (wide) errors.push(`${path}: przewijanie w poziomie przy ${width} px`);
  }
  return errors;
}

async function keyboardErrors(browser, baseUrl, path) {
  return withPage(browser, { width: 1280, height: 800 }, `${baseUrl}${path}`, async (page) => {
    const errors = [];
    await page.keyboard.press("Tab");
    const first = await page.evaluate(() => document.activeElement?.getAttribute("href"));
    if (first !== "#content") errors.push(`${path}: pierwszym elementem w kolejności Tab nie jest odsyłacz „Przejdź do treści”`);
    const small = await page.evaluate((min) => [...document.querySelectorAll("a, button, summary")].filter((node) => {
      const box = node.getBoundingClientRect();
      const inline = getComputedStyle(node).display === "inline" && node.tagName === "A" && node.closest("p, li");
      return box.width > 0 && !inline && (box.width < min || box.height < min);
    }).map((node) => node.textContent.trim().slice(0, 30)), MIN_TARGET_PX);
    errors.push(...small.map((label) => `${path}: cel dotyku mniejszy niż ${MIN_TARGET_PX} px („${label}”)`));
    return errors;
  });
}

/** Kontrole przeglądarkowe wersji: axe w obu motywach i szerokościach, przewijanie, klawiatura i cele dotyku. */
export async function browserErrors(baseUrl, paths) {
  const browser = await chromium.launch({ args: ["--no-sandbox"] });
  try {
    const errors = [];
    for (const path of paths) {
      errors.push(...(await axeErrors(browser, baseUrl, path)), ...(await overflowErrors(browser, baseUrl, path)), ...(await keyboardErrors(browser, baseUrl, path)));
    }
    return errors;
  } finally {
    await browser.close();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
