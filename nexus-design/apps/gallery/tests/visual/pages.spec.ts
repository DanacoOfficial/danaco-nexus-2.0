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
