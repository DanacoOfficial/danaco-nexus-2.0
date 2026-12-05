// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/screenshots.spec.ts
// Responsibility:   Implements screenshots.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { test } from "@playwright/test";

const OUTPUT_DIR = process.env["SCREENSHOT_DIR"];
const WIDTHS = [360, 1280] as const;
const THEMES = ["light", "dark"] as const;

test.skip(OUTPUT_DIR === undefined, "Zrzuty powstają tylko po ustawieniu SCREENSHOT_DIR");

for (const width of WIDTHS) {
  for (const theme of THEMES) {
    test(`zrzut strony przykładowej ${String(width)} px, motyw ${theme}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/");
      await page.selectOption("#theme-select", theme);
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({
        path: `${OUTPUT_DIR ?? ""}/gallery-${String(width)}-${theme}.png`,
        fullPage: true,
      });
    });
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
