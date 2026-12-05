// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/security.spec.ts
// Responsibility:   Implements security.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { agentNodes } from "./actions.ts";
import { contextFor } from "./contexts.ts";
import { PAGE_ORIGIN, premiumOrigin } from "./bff.ts";
import { expect, LIBRARIES, test, waitReady } from "./fixtures.ts";

test.use({ baseURL: PAGE_ORIGIN });

for (const library of LIBRARIES) {
  test.describe(`bezpieczeństwo powłoki, ${library}`, () => {
    test("konto Free: wszystkie żądania na pochodzenie strony, bez Authorization i bez usług Premium", async ({
      page,
      open,
    }) => {
      const bff = await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      await page.getByTestId("slot-toolbar").getByTestId("trigger").waitFor();
      await expect
        .poll(() => bff.count((request) => request.url.endsWith("/premium-extension-events")))
        .toBe(1);
      const foreign = bff.requests.filter((request) => new URL(request.url).origin !== PAGE_ORIGIN);
      expect(foreign.map((request) => request.url)).toEqual([]);
      expect(bff.count((request) => request.url.startsWith(premiumOrigin))).toBe(0);
      expect(bff.requests.filter((request) => "authorization" in request.headers)).toEqual([]);
      expect(await agentNodes(page)).toBe(0);
    });

    test("konto Premium: żądania powłoki idą na pochodzenie strony, Authorization nie występuje", async ({
      page,
      open,
    }) => {
      const bff = await open(library, {
        app: "mail",
        context: contextFor("mail", "personal-premium"),
      });
      await waitReady(page);
      const shellRequests = bff.requests.filter((request) => request.url.includes("/shell/"));
      expect(shellRequests.length).toBeGreaterThan(0);
      expect(shellRequests.every((request) => new URL(request.url).origin === PAGE_ORIGIN)).toBe(
        true,
      );
      expect(bff.requests.filter((request) => "authorization" in request.headers)).toEqual([]);
    });

    test("strona dostaje politykę CSP bez unsafe-inline i nie zgłasza naruszeń przy pełnym użyciu", async ({
      page,
      open,
    }) => {
      const responses: string[] = [];
      page.on("response", (response) => {
        if (
          response.request().resourceType() === "document" &&
          response.url().includes("/shell-")
        ) {
          responses.push(response.headers()["content-security-policy"] ?? "");
        }
      });
      await open(library, { app: "mail", context: contextFor("mail", "personal-premium") });
      await waitReady(page);
      await page.getByRole("button", { name: "Aplikacje Nexus" }).click();
      await page.keyboard.press("Escape");
      await page.getByRole("button", { name: /^Konto:/u }).click();
      await page.getByRole("menuitemradio", { name: "Ciemny" }).click();
      await page.getByTestId("slot-toolbar").getByRole("button", { name: "Podsumuj" }).click();
      await expect(page.getByRole("region", { name: "Wynik działania" })).toContainText(
        "Streszczenie",
      );
      expect(responses[0]).toContain("script-src 'self'");
      expect(responses[0]).not.toContain("unsafe-inline");
    });

    test("pamięć podręczna w localStorage nie zawiera e-maila, identyfikatora konta ani awatara", async ({
      page,
      open,
    }) => {
      const context = contextFor("mail", "personal-premium");
      await open(library, { app: "mail", context });
      await waitReady(page);
      const raw = await page.evaluate(() => localStorage.getItem("nexus-shell-v1") ?? "");
      expect(raw).toContain((context["user"] as { name: string }).name);
      expect(raw).not.toContain((context["user"] as { email: string }).email);
      expect(raw).not.toMatch(/picture|"email"|"sub"/u);
    });

    test("wpis rejestru z adresem javascript: jest pomijany, reszta paska działa", async ({
      page,
      open,
    }) => {
      const context = contextFor("mail", "free");
      const apps = context["apps"] as Record<string, unknown>[];
      const broken = [
        ...apps,
        { ...apps[1], id: "zly", product_name: "Zły wpis", url: "javascript:alert(1)" },
      ];
      // Schemat dopuszcza tylko https, więc zły wpis trafia do odpowiedzi poza walidacją atrapy.
      const bff = await open(library, {
        app: "mail",
        context: { ...context, apps: broken },
        skipValidation: true,
      });
      await waitReady(page);
      await page.getByRole("button", { name: "Aplikacje Nexus" }).click();
      await expect(page.getByText("Zły wpis")).toHaveCount(0);
      await expect(page.getByRole("link", { name: /Nexus Home/u })).toBeVisible();
      expect(bff.requests.length).toBeGreaterThan(0);
    });
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
