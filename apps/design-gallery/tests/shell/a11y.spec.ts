// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/a11y.spec.ts
// Responsibility:   Implements a11y.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { AxeBuilder } from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { openAccountMenu, openSwitcher } from "./actions.ts";
import { PAGE_ORIGIN, premiumOrigin } from "./bff.ts";
import { contextFor } from "./contexts.ts";
import { expect, LIBRARIES, shellOf, test, waitReady } from "./fixtures.ts";

test.use({ baseURL: PAGE_ORIGIN });

const BLOCKING = new Set(["serious", "critical", "moderate"]);

async function blockingViolations(page: Page): Promise<string[]> {
  // Kontrast liczy się dopiero po zakończeniu animacji wejścia okien i menu.
  await page.evaluate(() =>
    Promise.allSettled(
      document
        .getAnimations()
        .filter((animation) => animation.effect?.getComputedTiming().iterations !== Infinity)
        .map((animation) => animation.finished),
    ),
  );
  const result = await new AxeBuilder({ page }).analyze();
  return result.violations
    .filter((violation) => BLOCKING.has(violation.impact ?? ""))
    .map(
      (violation) =>
        `${violation.id}: ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`,
    );
}

for (const library of LIBRARIES) {
  test.describe(`dostępność powłoki, ${library}`, () => {
    for (const theme of ["light", "dark"] as const) {
      test(`axe: pasek, przełącznik, menu konta i baner, motyw ${theme}`, async ({
        page,
        open,
      }) => {
        await page.emulateMedia({ colorScheme: theme });
        const premium = {
          status: 402,
          body: {
            type: "https://danaco-nexus.pl/problems/premium-required",
            status: 402,
            service: "agent",
            reason: "plan_without_ai",
          },
        };
        await open(library, {
          app: "mail",
          context: contextFor("mail", "personal-premium"),
          demo: { premium },
        });
        await waitReady(page);
        expect(await blockingViolations(page)).toEqual([]);
        await openSwitcher(page);
        expect(await blockingViolations(page)).toEqual([]);
        await page.keyboard.press("Escape");
        await openAccountMenu(page);
        expect(await blockingViolations(page)).toEqual([]);
        await page.keyboard.press("Escape");
        await page.getByTestId("call-premium").click();
        await expect(page.locator(".nx-banner")).toBeVisible();
        expect(await blockingViolations(page)).toEqual([]);
      });
    }

    test("2.4.1 i 2.4.3: pierwszy Tab ustawia fokus na odnośniku do treści, kolejność zgodna z wykazem", async ({
      page,
      open,
    }) => {
      const context = contextFor("mail", "personal-premium");
      await open(library, { app: "mail", context });
      await waitReady(page);
      await page.keyboard.press("Tab");
      await expect(page.getByRole("link", { name: "Przejdź do treści" })).toBeFocused();
      const order: string[] = [];
      for (let step = 0; step < 5; step += 1) {
        await page.keyboard.press("Tab");
        order.push(
          await page.evaluate(() => document.activeElement?.getAttribute("aria-label") ?? ""),
        );
      }
      expect(order).toEqual([
        "Aplikacje Nexus",
        "Szukaj",
        "Agent Nexus",
        "Powiadomienia, nieprzeczytane: 2",
        `Konto: ${(context["user"] as { name: string }).name}`,
      ]);
      await page.getByRole("link", { name: "Przejdź do treści" }).focus();
      await page.keyboard.press("Enter");
      await expect(page.locator("#content")).toBeFocused();
    });

    test("2.1.2: okno przełącznika zamyka Esc i oddaje fokus przyciskowi, Tab nie opuszcza okna", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      await openSwitcher(page);
      for (let step = 0; step < 8; step += 1) {
        await page.keyboard.press("Tab");
        expect(
          await page.evaluate(() =>
            Boolean(document.activeElement?.closest(".nx-shell__switcher")),
          ),
        ).toBe(true);
      }
      await page.keyboard.press("Escape");
      await expect(page.getByRole("dialog", { name: "Aplikacje Nexus" })).toHaveCount(0);
      await expect(page.getByRole("button", { name: "Aplikacje Nexus" })).toBeFocused();
    });

    test("2.5.8: elementy powłoki mają co najmniej 40 na 40 px, a pole wyszukiwania 40 px wysokości", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "personal-premium") });
      await waitReady(page);
      const sizes = await shellOf(page)
        .locator("button, a[href], input")
        .evaluateAll((nodes) =>
          nodes
            .filter((node) => node.getBoundingClientRect().width > 0)
            .filter((node) => !node.classList.contains("nx-shell__skip"))
            .map((node) => {
              const box = node.getBoundingClientRect();
              return {
                name: node.getAttribute("aria-label") ?? node.getAttribute("class") ?? "",
                width: box.width,
                height: box.height,
              };
            }),
        );
      expect(sizes.length).toBeGreaterThanOrEqual(5);
      for (const size of sizes) {
        expect(size.height, size.name).toBeGreaterThanOrEqual(40);
        if (!size.name.includes("search")) expect(size.width, size.name).toBeGreaterThanOrEqual(40);
      }
    });

    test("1.4.10: przy 320 px strona nie przewija się poziomo, pasek zachowuje 56 px", async ({
      page,
      open,
    }) => {
      await page.setViewportSize({ width: 320, height: 700 });
      await open(library, { app: "mail", context: contextFor("mail", "personal-premium") });
      await waitReady(page);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
        320,
      );
      expect(
        await page
          .locator(".nx-shell__bar")
          .evaluate((node) => node.getBoundingClientRect().height),
      ).toBe(56);
      await expect(page.getByRole("button", { name: "Otwórz wyszukiwanie" })).toBeVisible();
      await page.getByRole("button", { name: "Otwórz wyszukiwanie" }).click();
      await expect(page.getByRole("searchbox", { name: "Szukaj" })).toBeFocused();
      await page.keyboard.press("Escape");
      await expect(page.getByRole("button", { name: "Otwórz wyszukiwanie" })).toBeFocused();
    });

    test("1.4.10: w stanie offline przy 360 px pasek mieści się w oknie, znacznik zostaje w drzewie dostępności", async ({
      page,
      open,
    }) => {
      await page.setViewportSize({ width: 360, height: 700 });
      await open(library, { app: "mail", context: contextFor("mail", "personal-premium") });
      await waitReady(page);
      await page.unroute("**/api/**");
      await page.route("**/api/**", (route) => route.abort("internetdisconnected"));
      await page.reload();
      await expect(shellOf(page)).toHaveAttribute("data-status", "offline");
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
        360,
      );
      const account = page.getByRole("button", { name: /^Konto:/u });
      const box = await account.boundingBox();
      expect((box?.x ?? 0) + (box?.width ?? 0)).toBeLessThanOrEqual(360);
      await expect(page.getByText("Bez połączenia")).toHaveCount(1);
    });

    test("2.4.11: scroll-padding-top równy wysokości paska chroni fokus przed zasłonięciem", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      const padding = await page.evaluate(
        () => getComputedStyle(document.documentElement).scrollPaddingTop,
      );
      expect(padding).toBe("56px");
    });

    test("2.3.3: przy ograniczonym ruchu czasy przejść powłoki są zerowe", async ({
      page,
      open,
    }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      const durations = await page
        .locator(".nx-shell__button")
        .evaluateAll((nodes) => nodes.map((node) => getComputedStyle(node).transitionDuration));
      expect(new Set(durations)).toEqual(new Set(["0s"]));
    });

    test("4.1.3: komunikaty o stanie trafiają do regionu aria-live", async ({ page, open }) => {
      await open(library, {
        app: "mail",
        context: contextFor("mail", "free"),
        preferencesStatuses: [500],
      });
      await waitReady(page);
      await openAccountMenu(page);
      await page.getByRole("menuitemradio", { name: "Ciemny" }).click();
      await expect(
        page.getByRole("status").filter({ hasText: "Nie udało się zapisać motywu." }),
      ).toBeVisible();
    });

    test("3.2.3: drzewo dostępności paska jest takie samo w każdej aplikacji poza nazwą bieżącej", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      const mail = await shellOf(page).ariaSnapshot();
      const other = await page.context().newPage();
      const { installBff } = await import("./bff.ts");
      await installBff(other, { app: "calendar", context: contextFor("calendar", "free") });
      await other.goto(`/shell-${library}.html?app=calendar`);
      await expect(other.locator(".nx-shell")).toHaveAttribute("data-status", "ready");
      const calendar = await other.locator(".nx-shell").ariaSnapshot();
      expect(calendar.replace("Nexus Calendar", "Nexus Mail")).toBe(mail);
      expect(premiumOrigin).toContain("https://");
    });
  });
}

test("3.2.3: pasek w React i Lit ma to samo drzewo dostępności", async ({ page, open }) => {
  const snapshots: string[] = [];
  for (const library of LIBRARIES) {
    await open(library, { app: "mail", context: contextFor("mail", "personal-premium") });
    await waitReady(page);
    snapshots.push(await shellOf(page).ariaSnapshot());
    await page.unrouteAll();
  }
  expect(snapshots[0]).toBe(snapshots[1]);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
