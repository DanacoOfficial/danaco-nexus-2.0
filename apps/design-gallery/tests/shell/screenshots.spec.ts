// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/screenshots.spec.ts
// Responsibility:   Implements screenshots.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Page } from "@playwright/test";
import { openAccountMenu, openSwitcher } from "./actions.ts";
import { PAGE_ORIGIN } from "./bff.ts";
import { contextFor } from "./contexts.ts";
import { problemBody } from "./contracts.ts";
import { expect, LIBRARIES, test, waitReady } from "./fixtures.ts";

test.use({ baseURL: PAGE_ORIGIN });

const OUTPUT_DIR = process.env["DANACO_NEXUS_2_DESIGN_SCREENSHOT_DIR"];
const WIDTHS = [360, 1280] as const;
const THEMES = ["light", "dark"] as const;
const UPGRADE = "https://home.danaco-nexus.pl/premium?from=mail";

async function capture(
  page: Page,
  name: string,
  library: string,
  width: number,
  theme: string,
): Promise<void> {
  if (OUTPUT_DIR === undefined) return;
  await page.evaluate(() =>
    Promise.allSettled(
      document
        .getAnimations()
        .filter((animation) => animation.effect?.getComputedTiming().iterations !== Infinity)
        .map((animation) => animation.finished),
    ),
  );
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => [...document.images].every((image) => image.complete));
  await page.screenshot({ path: `${OUTPUT_DIR}/${library}-${theme}-${String(width)}-${name}.png` });
}

const STATES = [
  "page",
  "switcher",
  "account-menu",
  "banner-402",
  "banner-429",
  "offline",
] as const;

for (const library of LIBRARIES) {
  for (const theme of THEMES) {
    for (const width of WIDTHS) {
      test(`zrzuty powłoki: ${library}, motyw ${theme}, ${String(width)} px`, async ({
        page,
        open,
      }) => {
        await page.setViewportSize({ width, height: 800 });
        await page.emulateMedia({ colorScheme: theme });
        const premium = problemBody("premium-required", {
          service: "agent",
          reason: "plan_without_ai",
          upgrade_url: UPGRADE,
        });
        const limit = problemBody("plan-limit-exceeded", {
          limit_name: "mailboxes",
          limit: 3,
          used: 3,
          unit: "skrzynek",
          plan: "free",
          upgrade_url: UPGRADE,
        });
        limit.body["detail"] = "Wykorzystano limit skrzynek w Twoim planie.";
        const bff = await open(library, {
          app: "mail",
          context: contextFor("mail", "personal-premium"),
          demo: { premium, limit },
        });
        await waitReady(page);
        await capture(page, STATES[0], library, width, theme);

        await openSwitcher(page);
        await capture(page, STATES[1], library, width, theme);
        await page.keyboard.press("Escape");

        await openAccountMenu(page);
        await capture(page, STATES[2], library, width, theme);
        await page.keyboard.press("Escape");

        await page.getByTestId("call-premium").click();
        await expect(page.locator(".nx-banner")).toBeVisible();
        await capture(page, STATES[3], library, width, theme);
        await page.getByRole("button", { name: "Zamknij komunikat" }).click();

        await page.getByTestId("call-limit").click();
        await expect(page.locator(".nx-banner[data-kind='plan-limit']")).toBeVisible();
        await capture(page, STATES[4], library, width, theme);

        await page.unroute("**/api/**");
        await page.route("**/api/**", (route) => route.abort("internetdisconnected"));
        await page.reload();
        await expect(page.locator(".nx-shell")).toHaveAttribute("data-status", "offline");
        await capture(page, STATES[5], library, width, theme);
        expect(bff.requests.length).toBeGreaterThan(0);
      });
    }
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
