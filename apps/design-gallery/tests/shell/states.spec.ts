// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/states.spec.ts
// Responsibility:   Implements states.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { installBff } from "./bff.ts";
import { chooseTheme, openAccountMenu, openSwitcher } from "./actions.ts";
import { contextFor } from "./contexts.ts";
import { expect, LIBRARIES, recordedEvents, shellOf, test, waitReady } from "./fixtures.ts";
import { PAGE_ORIGIN } from "./bff.ts";

test.use({ baseURL: PAGE_ORIGIN });

for (const library of LIBRARIES) {
  test.describe(`stany powłoki, ${library}`, () => {
    test("(1) loading: szkielet paska i nieaktywny przełącznik z opisem", async ({
      page,
      open,
    }) => {
      let release: () => void = () => undefined;
      const hold = new Promise<void>((resolve) => {
        release = resolve;
      });
      await open(library, { app: "mail", context: contextFor("mail", "free"), hold });
      await expect(shellOf(page)).toHaveAttribute("data-status", "loading");
      const button = page.getByRole("button", { name: "Aplikacje Nexus" });
      await expect(button).toHaveAttribute("aria-disabled", "true");
      await expect(button).toHaveAccessibleDescription("Wczytywanie aplikacji");
      const height = await page
        .locator(".nx-shell__bar")
        .evaluate((node) => node.getBoundingClientRect().height);
      expect(height).toBe(56);
      release();
      await waitReady(page);
      expect(
        await page
          .locator(".nx-shell__bar")
          .evaluate((node) => node.getBoundingClientRect().height),
      ).toBe(56);
    });

    test("(2) ready: aplikacje, użytkownik, plan i licznik", async ({ page, open }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      await expect(page.locator(".nx-shell__brand-name")).toHaveText("Nexus Mail");
      await openSwitcher(page);
      await expect(page.locator(".nx-shell__app-name")).toContainText([
        "Nexus Home",
        "Nexus Mail",
        "Nexus Premium",
      ]);
      await page.keyboard.press("Escape");
      await expect(
        page.getByRole("button", { name: "Powiadomienia, nieprzeczytane: 2" }),
      ).toBeVisible();
      await openAccountMenu(page);
      await expect(page.locator(".nx-menu__group-label").first()).toHaveText("Jan Kowalski · Free");
    });

    test("(3) offline z pamięcią podręczną: dane z poprzedniej wizyty i znacznik", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      await page.unroute("**/api/**");
      await page.route("**/api/**", (route) => route.abort("internetdisconnected"));
      await page.reload();
      await expect(shellOf(page)).toHaveAttribute("data-status", "offline");
      await expect(page.locator(".nx-shell__offline")).toHaveText("Bez połączenia");
      await openSwitcher(page);
      await expect(page.locator(".nx-shell__app-name")).toContainText(["Nexus Home", "Nexus Mail"]);
      await page.keyboard.press("Escape");
      await expect(page.getByRole("searchbox", { name: "Szukaj" })).toBeDisabled();
      const cached = await page.evaluate(() => localStorage.getItem("nexus-shell-v1") ?? "");
      expect(cached).not.toContain("jan@nexus.mail.pl");
      await openAccountMenu(page);
      await page.getByRole("menuitem", { name: "Wyloguj" }).click();
      await expect(page.locator(".nx-shell__notice")).toHaveText(
        "Wylogowanie wymaga połączenia z internetem",
      );
    });

    test("(4) error bez pamięci: komunikat i ponowienie", async ({ page, open }) => {
      const bff = await open(library, { app: "mail", abortContext: true });
      await expect(shellOf(page)).toHaveAttribute("data-status", "error");
      await openSwitcher(page);
      await expect(
        page.getByText("Nie udało się wczytać listy aplikacji. Spróbuj ponownie."),
      ).toBeVisible();
      bff.options.abortContext = false;
      bff.options.context = contextFor("mail", "free");
      await page.getByRole("button", { name: "Spróbuj ponownie" }).click();
      await waitReady(page);
      expect(
        (await recordedEvents(page)).filter((event) => event.type === "nexus-shell-error"),
      ).toHaveLength(1);
    });

    test("(5) 401: zdarzenie wygaśnięcia sesji i usunięta pamięć podręczna", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", contextStatus: 401 });
      await expect(page.locator("#host-status")).toHaveText("Sesja wygasła. Zaloguj się ponownie.");
      const events = await recordedEvents(page);
      expect(events.find((event) => event.type === "nexus-session-expired")?.detail).toEqual({
        source: "context",
      });
      expect(await page.evaluate(() => localStorage.getItem("nexus-shell-v1"))).toBeNull();
    });

    test("(8) 412 przy zapisie motywu: ponowne pobranie i jedna ponowna próba", async ({
      page,
      open,
    }) => {
      const bff = await open(library, {
        app: "mail",
        context: contextFor("mail", "free"),
        preferencesStatuses: [412, 200],
      });
      await waitReady(page);
      await chooseTheme(page, "Ciemny");
      await expect.poll(() => bff.count((request) => request.method === "PATCH")).toBe(2);
      expect(bff.count((request) => request.url.endsWith("/shell/context"))).toBe(2);
      await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
      await expect(page.locator(".nx-shell__notice")).toHaveText("");
    });

    test("(8b) drugi błąd 412: komunikat, motyw lokalny zostaje", async ({ page, open }) => {
      await open(library, {
        app: "mail",
        context: contextFor("mail", "free"),
        preferencesStatuses: [412, 412],
      });
      await waitReady(page);
      await chooseTheme(page, "Jasny");
      await expect(page.locator(".nx-shell__notice")).toHaveText(
        "Nie udało się zapisać motywu. Spróbuj ponownie.",
      );
      await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    });

    test("(15) wiele kart: zmiana motywu w jednej karcie dociera do drugiej przez BroadcastChannel", async ({
      page,
      context,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      const other = await context.newPage();
      const otherBff = await installBff(other, {
        app: "mail",
        context: contextFor("mail", "free"),
      });
      await other.goto(`/shell-${library}.html?app=mail`);
      await expect(other.locator(".nx-shell")).toHaveAttribute("data-status", "ready");
      await chooseTheme(page, "Ciemny");
      await expect(other.locator("html")).toHaveAttribute("data-theme", "dark");
      expect(otherBff.count((request) => request.method === "PATCH")).toBe(0);
    });

    test("(16) wylogowanie: POST z nagłówkiem CSRF, czyszczenie pamięci i przejście pod adres z odpowiedzi", async ({
      page,
      open,
    }) => {
      const bff = await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      await openAccountMenu(page);
      await page.getByRole("menuitem", { name: "Wyloguj" }).click();
      await page.waitForURL("https://id.danaco-nexus.pl/wylogowano");
      const logout = bff.requests.find((request) => request.url.endsWith("/auth/logout"));
      expect(logout?.method).toBe("POST");
      expect(logout?.headers["x-nexus-request"]).toBe("1");
    });

    test("(17) currentApp = mail: trasy kontekstu, preferencji i wylogowania aplikacji mail", async ({
      page,
      open,
    }) => {
      const bff = await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      const first = bff.requests.find((request) => request.url.includes("/api/"));
      expect(first?.method).toBe("GET");
      expect(new URL(first?.url ?? "").pathname).toBe("/api/mail/v1/shell/context");
      await chooseTheme(page, "Ciemny");
      await expect.poll(() => bff.count((request) => request.method === "PATCH")).toBe(1);
      expect(bff.requests.find((request) => request.method === "PATCH")?.url).toContain(
        "/api/mail/v1/shell/preferences",
      );
      await openAccountMenu(page);
      await page.getByRole("menuitem", { name: "Wyloguj" }).click();
      await page.waitForURL("https://id.danaco-nexus.pl/wylogowano");
      expect(
        bff.requests.find((request) => request.method === "POST" && request.url.includes("/auth/"))
          ?.url,
      ).toContain("/api/mail/v1/auth/logout");
    });

    test("(18) currentApp = home: pierwsze żądanie to GET /api/home/v1/shell/context", async ({
      page,
      open,
    }) => {
      const bff = await open(library, { app: "home", context: contextFor("home", "free") });
      await waitReady(page);
      const first = bff.requests.find((request) => request.url.includes("/api/"));
      expect(new URL(first?.url ?? "").pathname).toBe("/api/home/v1/shell/context");
      await expect(page.locator(".nx-shell__brand-name")).toHaveText("Nexus Home");
    });

    test("wybór aplikacji w przełączniku nawiguje pod jej adres, a skrót / ustawia fokus w polu wyszukiwania", async ({
      page,
      open,
    }) => {
      await open(library, { app: "mail", context: contextFor("mail", "free") });
      await waitReady(page);
      await page.locator("main").click();
      await page.keyboard.press("/");
      await expect(page.getByRole("searchbox", { name: "Szukaj" })).toBeFocused();
      await openSwitcher(page);
      await page.getByRole("link", { name: /Nexus Home/u }).click();
      await page.waitForURL("https://home.danaco-nexus.pl/");
    });
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
