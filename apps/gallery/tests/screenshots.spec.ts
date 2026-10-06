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
