// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/plans.spec.ts
// Responsibility:   Implements plans.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { agentNodes } from "./actions.ts";
import { galleryExtensions, contextFor, type Json } from "./contexts.ts";
import { problemBody } from "./contracts.ts";
import { expect, LIBRARIES, shellOf, test, waitReady } from "./fixtures.ts";
import { PAGE_ORIGIN } from "./bff.ts";
import { premiumOrigin } from "./bff.ts";

const REASONS = [
  ["plan_without_ai", "Agent Nexus jest w planach z Agentem Nexus.", "Zobacz plany"],
  [
    "account_unverified",
    "Potwierdź adres e-mail, aby korzystać z tej funkcji.",
    "Potwierdź adres e-mail",
  ],
  ["account_trial", "Konto próbne nie obejmuje tej funkcji.", "Załóż bezpłatne konto"],
  ["subscription_ended", "Twój plan wygasł. Twoje dane są zachowane.", "Wznów plan"],
  ["plan_not_business", "Agent Nexus jest w planie Business.", "Przejdź na Business"],
  ["nieznana_wartosc", "Agent Nexus jest w planach z Agentem Nexus.", "Zobacz plany"],
] as const;

const UPGRADE = "https://home.danaco-nexus.pl/premium?from=mail";

test.use({ baseURL: PAGE_ORIGIN });

for (const library of LIBRARIES) {
  test.describe(`plany i banery, ${library}`, () => {
    for (const [reason, title, action] of REASONS) {
      test(`(6) 402 premium-required, reason ${reason}: baner z tytułem i przyciskiem`, async ({
        page,
        open,
      }) => {
        const premium = problemBody("premium-required", {
          service: "agent",
          reason,
          upgrade_url: UPGRADE,
        });
        await open(library, {
          app: "mail",
          context: contextFor("mail", "free"),
          demo: { premium },
        });
        await waitReady(page);
        await page.getByTestId("call-premium").click();
        const banner = page.locator(".nx-banner[data-kind='premium-required']");
        await expect(banner).toBeVisible();
        await expect(banner).toMatchAriaSnapshot(`
          - status:
            - paragraph: ${title}
            - button "${action}"
            - button "Zamknij komunikat"
        `);
        await expect(banner).toHaveAttribute("role", "status");
        await page.getByRole("button", { name: action }).click();
        await page.waitForURL(UPGRADE);
      });
    }

    test("(6) zamknięcie baneru ukrywa go do końca sesji karty dla pary usługa i powód", async ({
      page,
      open,
    }) => {
      const premium = problemBody("premium-required", {
        service: "agent",
        reason: "plan_without_ai",
        upgrade_url: UPGRADE,
      });
      await open(library, { app: "mail", context: contextFor("mail", "free"), demo: { premium } });
      await waitReady(page);
      await page.getByTestId("call-premium").click();
      await page.getByRole("button", { name: "Zamknij komunikat" }).click();
      await expect(page.locator(".nx-banner")).toHaveCount(0);
      await page.getByTestId("call-premium").click();
      await expect(page.locator(".nx-banner")).toHaveCount(0);
    });

    for (const [label, fixture] of [
      ["free", "free"],
      ["premium", "personal-premium"],
    ] as const) {
      test(`(7) 429 plan-limit-exceeded dla planu ${label}: baner ze zużyciem i propozycją planu`, async ({
        page,
        open,
      }) => {
        const limit = problemBody("plan-limit-exceeded", {
          limit_name: "mailboxes",
          limit: 3,
          used: 3,
          unit: "skrzynek",
          plan: label,
          upgrade_url: UPGRADE,
        });
        limit.body["detail"] = "Wykorzystano limit skrzynek w Twoim planie.";
        const context = contextFor("mail", fixture);
        await open(library, { app: "mail", context, demo: { limit } });
        await waitReady(page);
        await page.getByTestId("call-limit").click();
        const banner = page.locator(".nx-banner[data-kind='plan-limit']");
        await expect(banner.locator(".nx-banner__title")).toHaveText(
          "Wykorzystano limit skrzynek w Twoim planie.",
        );
        await expect(banner.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "100");
        await expect(banner.getByRole("progressbar")).toHaveAttribute(
          "aria-valuetext",
          "Wykorzystano 3 z 3 skrzynek",
        );
        const upgrade = context["upgrade_to"] as string | null;
        const expected =
          upgrade === null
            ? "Zobacz plany"
            : `Przejdź na ${upgrade.charAt(0).toUpperCase()}${upgrade.slice(1)}`;
        await expect(banner.getByRole("button", { name: expected })).toBeVisible();
      });
    }

    const WITHOUT_AGENT: [string, string, Json][] = [
      ["(9) konto próbne", "trial", {}],
      ["(10) konto niepotwierdzone", "unverified", {}],
      ["(11) Free", "free", {}],
      [
        "(12) Personal Standard",
        "free",
        { plan: "standard", tier: "standard", paid_state: "active" },
      ],
    ];
    for (const [name, fixture, patch] of WITHOUT_AGENT) {
      test(`${name}: slot shell.bar.agent bez węzła i bez żądań do usług Premium`, async ({
        page,
        open,
      }) => {
        const bff = await open(library, {
          app: "mail",
          context: contextFor("mail", fixture as "free", patch),
        });
        await waitReady(page);
        expect(await agentNodes(page)).toBe(0);
        await expect(page.getByRole("button", { name: "Agent Nexus", exact: true })).toHaveCount(0);
        expect(bff.count((request) => request.url.startsWith(premiumOrigin))).toBe(0);
        await expect(page.getByTestId("slot-toolbar").getByTestId("trigger")).toBeVisible();
        for (const placement of [
          "context_menu",
          "side_panel",
          "empty_state",
          "search_results",
          "dashboard_card",
        ]) {
          const hostNodes = page.getByTestId(`slot-${placement}`).locator("nx-extension-slot");
          const inside = await page
            .getByTestId(`slot-${placement}`)
            .evaluate(
              (node) =>
                [...node.querySelectorAll("*")].filter(
                  (element) => element.localName !== "nx-extension-slot",
                ).length,
            );
          expect(inside, `placement ${placement}`).toBe(0);
          if ((await hostNodes.count()) > 0) {
            expect(
              await hostNodes.evaluate(
                (node) => node.childElementCount + (node.shadowRoot?.childElementCount ?? 0),
              ),
            ).toBe(0);
          }
        }
      });
    }

    for (const [name, fixture] of [
      ["(13) plan z AI aktywny", "personal-premium"],
      ["(14) okres łaski", "business-member"],
    ] as const) {
      test(`${name}: slot shell.bar.agent widoczny, punkty rozszerzeń aktywne`, async ({
        page,
        open,
      }) => {
        await open(library, { app: "mail", context: contextFor("mail", fixture) });
        await waitReady(page);
        await expect(page.locator('[data-point="shell.bar.agent"]')).toBeVisible();
        await expect(page.getByRole("button", { name: "Agent Nexus", exact: true })).toBeVisible();
        for (const placement of [
          "toolbar",
          "context_menu",
          "side_panel",
          "empty_state",
          "search_results",
          "dashboard_card",
        ]) {
          await expect(page.getByTestId(`slot-${placement}`)).toContainText("Podsumuj");
        }
      });
    }

    test("działanie punktu: jedno POST do usługi Premium, panel wyniku ze strumienia SSE", async ({
      page,
      open,
    }) => {
      const bff = await open(library, {
        app: "mail",
        context: contextFor("mail", "personal-premium"),
      });
      await waitReady(page);
      await page.getByTestId("slot-toolbar").getByRole("button", { name: "Podsumuj" }).click();
      await expect(page.getByRole("region", { name: "Wynik działania" })).toContainText(
        "Streszczenie wiadomości.",
      );
      const posts = bff.requests.filter(
        (request) => request.method === "POST" && request.url.startsWith(premiumOrigin),
      );
      expect(posts).toHaveLength(1);
      expect(posts[0]?.headers["idempotency-key"]).toBeTruthy();
      expect(posts[0]?.headers["x-nexus-request"]).toBe("1");
      expect(JSON.parse(posts[0]?.body ?? "{}")).toMatchObject({
        context: { app: "mail", type: "message", data: { id: "m-1" } },
      });
      await page.getByRole("button", { name: "Zamknij panel wyniku" }).click();
      await expect(page.getByRole("region", { name: "Wynik działania" })).toHaveCount(0);
    });

    test("zaślepka teaser: jedno viewed na kartę, activated po kliknięciu i przejście na ofertę z from", async ({
      page,
      open,
    }) => {
      const bff = await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      const events = (): number =>
        bff.count((request) => request.url.endsWith("/premium-extension-events"));
      await expect.poll(events).toBe(1);
      await page.getByTestId("trigger").click();
      await page.waitForURL("https://home.danaco-nexus.pl/premium?from=home.gallery.toolbar");
      const bodies = bff.requests
        .filter((request) => request.url.endsWith("/premium-extension-events"))
        .map((request) => JSON.parse(request.body ?? "{}") as Json);
      expect(bodies.map((body) => body["kind"])).toEqual(["viewed", "activated"]);
      expect(new Set(bodies.map((body) => body["session_id"])).size).toBe(1);
      expect(bodies[0]).toMatchObject({ extension_id: "home.gallery.toolbar", surface: "web" });
      expect(galleryExtensions()).toHaveLength(6);
    });

    test("okres łaski i plan Premium pokazują odznakę planu Premium w menu konta", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "business-member") });
      await waitReady(page);
      await page.getByRole("button", { name: /^Konto:/u }).click();
      await expect(page.locator(".nx-menu__group-label").first()).toContainText("Premium");
      await expect(shellOf(page)).toHaveAttribute("data-status", "ready");
    });
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
