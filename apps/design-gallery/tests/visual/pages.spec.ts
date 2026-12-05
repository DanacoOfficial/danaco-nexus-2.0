// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/visual/pages.spec.ts
// Responsibility:   Implements pages.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, test } from "@playwright/test";

const PAGES = [
  { library: "react", path: "/react.html" },
  { library: "lit", path: "/lit.html" },
] as const;
const THEMES = ["light", "dark", "amoled"] as const;
const WIDTHS = [360, 768, 1280] as const;

for (const { library, path } of PAGES) {
  for (const theme of THEMES) {
    for (const width of WIDTHS) {
      test(`wygląd strony ${library}, motyw ${theme}, ${String(width)} px`, async ({ page }) => {
        await page.setViewportSize({ width, height: 900 });
        await page.goto(path);
        await page.evaluate((name) => {
          document.documentElement.dataset["theme"] = name;
        }, theme);
        await page.evaluate(() => document.fonts.ready);
        await expect(page).toHaveScreenshot(`${library}-${theme}-${String(width)}.png`, {
          fullPage: true,
        });
      });
    }
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
