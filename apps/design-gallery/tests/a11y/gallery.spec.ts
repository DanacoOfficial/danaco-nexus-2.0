// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/a11y/gallery.spec.ts
// Responsibility:   Implements gallery.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const PAGES = ["/", "/react.html", "/lit.html"] as const;
const THEMES = ["light", "dark", "amoled"] as const;
const BLOCKING_IMPACTS = new Set(["serious", "critical", "moderate"]);
const MIN_TARGET_PX = 24;
const REFLOW_WIDTH = 320;

async function open(page: Page, path: string, theme: string): Promise<void> {
  await page.goto(path);
  await page.evaluate((name) => {
    document.documentElement.dataset["theme"] = name;
  }, theme);
  await page.evaluate(() => document.fonts.ready);
}

for (const path of PAGES) {
  test.describe(`dostępność ${path}`, () => {
    for (const theme of THEMES) {
      test(`axe: 0 naruszeń serious, critical i moderate, motyw ${theme}`, async ({ page }) => {
        await open(page, path, theme);
        const result = await new AxeBuilder({ page }).analyze();
        const blocking = result.violations.filter((violation) =>
          BLOCKING_IMPACTS.has(violation.impact ?? ""),
        );
        expect(
          blocking.map(
            (violation) =>
              `${violation.id}: ${violation.nodes.map((node) => node.html.slice(0, 120)).join(" | ")}`,
          ),
        ).toEqual([]);
      });
    }

    test("1.4.10: układ bez przewijania poziomego przy 320 px", async ({ page }) => {
      await page.setViewportSize({ width: REFLOW_WIDTH, height: 900 });
      await open(page, path, "light");
      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(width).toBeLessThanOrEqual(REFLOW_WIDTH);
    });

    test("2.5.8: cele mają 24 × 24 px albo zachowują odstęp od innych celów", async ({ page }) => {
      await open(page, path, "light");
      const violations = await page.evaluate((minimum) => {
        const targets = [
          ...document.querySelectorAll("button, a[href], [role=button], input:not([type=hidden])"),
        ].filter((element) => element.getBoundingClientRect().width > 0);
        const half = minimum / 2;
        return targets
          .filter((element) => {
            const box = element.getBoundingClientRect();
            if (box.width >= minimum && box.height >= minimum) return false;
            const cx = box.x + box.width / 2;
            const cy = box.y + box.height / 2;
            return targets.some((other) => {
              if (other === element || other.contains(element) || element.contains(other)) {
                return false;
              }
              const near = other.getBoundingClientRect();
              return (
                near.left < cx + half &&
                near.right > cx - half &&
                near.top < cy + half &&
                near.bottom > cy - half
              );
            });
          })
          .map((element) => element.outerHTML.slice(0, 80));
      }, MIN_TARGET_PX);
      expect(violations).toEqual([]);
    });

    test("2.3.3: preferencja ograniczenia ruchu zeruje czasy przejść", async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await open(page, path, "light");
      const durations = await page
        .locator("button")
        .evaluateAll((elements) =>
          elements.map((element) => getComputedStyle(element).transitionDuration),
        );
      expect(durations.filter((duration) => duration !== "0s")).toEqual([]);
    });
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
