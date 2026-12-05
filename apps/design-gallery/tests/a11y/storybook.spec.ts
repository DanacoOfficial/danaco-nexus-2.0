// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/a11y/storybook.spec.ts
// Responsibility:   Implements storybook.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { AxeBuilder } from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const DOCS_ORIGIN = "http://127.0.0.1:4174";
const BLOCKING_IMPACTS = new Set(["serious", "critical", "moderate"]);
const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const THEMES = ["light", "dark", "amoled"] as const;

interface IndexEntry {
  id: string;
  type: "story" | "docs";
}

test.use({ baseURL: DOCS_ORIGIN });

for (const theme of THEMES) {
  test(`axe: historie i strony zasad Storybook, motyw ${theme}`, async ({ page, request }) => {
    test.setTimeout(180_000);
    const index = (await (await request.get("/index.json")).json()) as {
      entries: Record<string, IndexEntry>;
    };
    const entries = Object.values(index.entries).filter(
      (entry) => entry.type === "story" || entry.id.startsWith("guidelines-"),
    );
    expect(entries.length).toBeGreaterThan(0);
    const blocking: string[] = [];
    for (const entry of entries) {
      const mode = entry.type === "story" ? "story" : "docs";
      await page.goto(`/iframe.html?id=${entry.id}&viewMode=${mode}&globals=theme:${theme}`);
      await page
        .locator("#storybook-root:not([hidden]) > *, #storybook-docs:not([hidden]) > *")
        .first()
        .waitFor();
      await page.evaluate(() => document.fonts.ready);
      // Kontrast liczy się dopiero po zakończeniu animacji wejścia okien.
      await page.evaluate(() =>
        Promise.allSettled(
          document
            .getAnimations()
            .filter((animation) => animation.effect?.getComputedTiming().iterations !== Infinity)
            .map((animation) => animation.finished),
        ),
      );
      const result = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
      for (const violation of result.violations) {
        if (BLOCKING_IMPACTS.has(violation.impact ?? "")) {
          blocking.push(`${entry.id}: ${violation.id}`);
        }
      }
    }
    expect(blocking).toEqual([]);
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
