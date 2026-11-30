// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { test } from "@playwright/test";

const OUTPUT_DIR = process.env["SCREENSHOT_DIR"];
const WIDTHS = [360, 1280] as const;
const THEMES = ["light", "dark"] as const;
const ENTRIES = [
  { id: "react-dane-i-stany--zakladki", name: "storybook-react-dane" },
  { id: "lit-elementy-nx--pola-formularza", name: "storybook-lit-pola" },
  { id: "zasady-tokeny-projektowe--docs", name: "storybook-zasady-tokeny", mode: "docs" },
  { id: "zasady-powłoka-aplikacji--docs", name: "storybook-zasady-powloka", mode: "docs" },
  { id: "zasady-system-projektowy--docs", name: "storybook-zasady-system", mode: "docs" },
] as const;

test.use({ baseURL: "http://127.0.0.1:4174" });
test.skip(OUTPUT_DIR === undefined, "Zrzuty powstają tylko po ustawieniu SCREENSHOT_DIR");

for (const entry of ENTRIES) {
  for (const width of WIDTHS) {
    for (const theme of THEMES) {
      test(`zrzut Storybook ${entry.name}, ${String(width)} px, motyw ${theme}`, async ({
        page,
      }) => {
        const mode = "mode" in entry ? entry.mode : "story";
        await page.setViewportSize({ width, height: 900 });
        await page.goto(`/iframe.html?id=${entry.id}&viewMode=${mode}&globals=theme:${theme}`);
        await page
          .locator("#storybook-root:not([hidden]) > *, #storybook-docs:not([hidden]) > *")
          .first()
          .waitFor();
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({
          path: `${OUTPUT_DIR ?? ""}/${entry.name}-${String(width)}-${theme}.png`,
          fullPage: true,
        });
      });
    }
  }
}
