// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/element-shell.test.ts
// Responsibility:   Implements element-shell.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import "../src/element/index.ts";
import {
  createShellDataSource,
  resetDismissedBanners,
  type ShellContext,
} from "../src/core/index.ts";
import type { NexusShellElement } from "../src/element/index.ts";
import { freeContext, jsonResponse, premiumContext } from "./support/fixtures.ts";
import { click, input, key, listen, q } from "../../design-lit/tests/support/dom.ts";
import { mountElement, update } from "./support/lit-mount.ts";

afterEach(() => {
  vi.unstubAllGlobals();
  resetDismissedBanners();
  document.documentElement.removeAttribute("data-theme");
});

async function shell(
  context: ShellContext | null,
  props: Record<string, unknown> = {},
  attributes: Record<string, string> = {},
  children = "",
) {
  return mountElement<NexusShellElement>(
    "nexus-shell",
    { context, ...props },
    { "current-app": "mail", ...attributes },
    children,
  );
}

function all(root: ParentNode, selector: string): HTMLElement[] {
  return [...root.querySelectorAll<HTMLElement>(selector)];
}

describe("nexus-shell: struktura", () => {
  it("rysuje odnośnik do treści, przełącznik, nazwę aplikacji, wyszukiwanie, powiadomienia i konto", async () => {
    const el = await shell(freeContext());
    expect(q(el, "a.nx-shell__skip").textContent.trim()).toBe("Przejdź do treści");
    expect(q(el, ".nx-shell__skip").getAttribute("href")).toBe("#content");
    const button = q(el, ".nx-shell__switcher > button");
    expect(button.getAttribute("aria-haspopup")).toBe("dialog");
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(q(el, ".nx-shell__brand-name").textContent).toBe("Nexus Mail");
    expect(q(el, "form[role=search] input").getAttribute("aria-label")).toBe("Szukaj");
    expect(q(el, "[aria-label='Powiadomienia, nieprzeczytane: 2']")).toBeTruthy();
    expect(q(el, ".nx-shell__count").textContent).toBe("2");
    expect(q(el, "[aria-label='Konto: Jan Kowalski']")).toBeTruthy();
  });

  it("kolejność fokusu odpowiada wykazowi", async () => {
    const el = await shell(premiumContext());
    const order = all(el, "a[href], .nx-shell__bar > * button, input")
      .filter((node) => !node.closest(".nx-shell__panel"))
      .map((node) => node.getAttribute("aria-label") ?? node.textContent.trim());
    expect(order.slice(0, 6)).toEqual([
      "Przejdź do treści",
      "Aplikacje Nexus",
      "Szukaj",
      "Agent Nexus",
      "Powiadomienia, nieprzeczytane: 2",
      "Konto: Jan Kowalski",
    ]);
  });

  it("w Free nie tworzy węzła punktu Agenta, także przy zawartości slotu agent", async () => {
    const el = await shell(
      freeContext(),
      {},
      {},
      '<button slot="agent" data-point="shell.bar.agent">Agent</button>',
    );
    expect(document.querySelector('[data-point="shell.bar.agent"], [slot=agent]')).toBeNull();
    expect(el.querySelector("[slot=agent]")).toBeNull();
  });

  it("w planie z Agentem pokazuje przycisk albo zawartość slotu agent", async () => {
    const el = await shell(premiumContext());
    expect(q(el, '[data-point="shell.bar.agent"]').getAttribute("aria-label")).toBe("Agent Nexus");
    el.remove();
    const custom = await shell(
      premiumContext(),
      {},
      {},
      '<button slot="agent" id="wlasny">Własny</button>',
    );
    expect(q(custom, "#wlasny")).toBeTruthy();
    expect(custom.querySelector('[data-point="shell.bar.agent"]')).toBeNull();
  });

  it("licznik nieprzeczytanych można nadpisać atrybutem i ukryć", async () => {
    const el = await shell(freeContext(), {}, { "unread-count": "120" });
    expect(q(el, ".nx-shell__count").textContent).toBe("99+");
    el.unreadCount = null;
    await update(el);
    expect(el.querySelector(".nx-shell__count")).toBeNull();
  });

  it("stan loading daje nieaktywny przełącznik z opisem", async () => {
    const el = await shell(null);
    const button = q(el, ".nx-shell__switcher > button");
    expect(button.getAttribute("aria-disabled")).toBe("true");
    expect(q(el, `#${button.getAttribute("aria-describedby") ?? ""}`).textContent).toBe(
      "Wczytywanie aplikacji",
    );
    click(button);
    await update(el);
    expect(el.querySelector(".nx-shell__panel")).toBeNull();
  });

  it("w układzie wąskim przycisk wyszukiwania otwiera pole, a Esc je zamyka", async () => {
    const el = await shell(freeContext(), {}, { compact: "" });
    expect(q(el, ".nx-shell").getAttribute("data-compact")).toBe("true");
    click(q(el, "[data-search-toggle]"));
    await update(el);
    expect(q(el, ".nx-shell").getAttribute("data-search-open")).toBe("true");
    key(q(el, ".nx-shell__search-input"), "Escape");
    await update(el);
    expect(q(el, ".nx-shell").getAttribute("data-search-open")).toBe("false");
  });
});

describe("nexus-shell: przełącznik aplikacji", () => {
  async function open(context: ShellContext): Promise<NexusShellElement> {
    const el = await shell(context);
    click(q(el, ".nx-shell__switcher > button"));
    await update(el);
    return el;
  }

  it("otwiera okno z sekcjami i wyróżnia aplikację bieżącą", async () => {
    const el = await open(premiumContext());
    expect(q(el, ".nx-shell__panel").getAttribute("role")).toBe("dialog");
    expect(all(el, ".nx-shell__section-title").map((node) => node.textContent)).toEqual([
      "Twoje aplikacje",
      "Nexus Premium",
    ]);
    expect(q(el, ".nx-shell__app[aria-current='page'] .nx-shell__app-name").textContent).toBe(
      "Nexus Mail",
    );
  });

  it("konto Free widzi jedną pozycję Nexus Premium zamiast zablokowanych aplikacji", async () => {
    const el = await open(freeContext());
    const names = all(el, ".nx-shell__app-name").map((node) => node.textContent);
    expect(names).toContain("Nexus Premium");
    expect(names).not.toContain("Agent Nexus");
  });

  it("wybór aplikacji wysyła anulowalne zdarzenie, a po anulowaniu nie nawiguje", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const el = await open(freeContext());
    el.addEventListener("nexus-app-switch", (event) => {
      event.preventDefault();
    });
    const seen = listen<{ from: string; to: string; url: string }>(el, "nexus-app-switch");
    click(all(el, ".nx-shell__app").find((node) => node.textContent.includes("Nexus Home")) ?? el);
    await update(el);
    expect(seen.details).toEqual([
      { from: "mail", to: "home", url: "https://home.danaco-nexus.pl/" },
    ]);
    expect(assign).not.toHaveBeenCalled();
    expect(el.querySelector(".nx-shell__panel")).toBeNull();
  });

  it("bez anulowania nawiguje pod adres aplikacji", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const el = await open(freeContext());
    click(
      all(el, ".nx-shell__app").find((node) => node.textContent.includes("Nexus Search")) ?? el,
    );
    expect(assign).toHaveBeenCalledWith("https://search.danaco-nexus.pl/");
  });

  it("Esc zamyka okno i wraca na przycisk", async () => {
    const el = await open(freeContext());
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    await update(el);
    await update(el);
    expect(el.querySelector(".nx-shell__panel")).toBeNull();
    expect(document.activeElement).toBe(q(el, ".nx-shell__switcher > button"));
  });

  it("pozycja w przerwie technicznej nie jest odnośnikiem", async () => {
    const context = freeContext();
    context.apps = context.apps.map((app) =>
      app.id === "search" ? { ...app, state: "maintenance" as const } : app,
    );
    const el = await open(context);
    const entry = all(el, "span.nx-shell__app").find((node) =>
      node.textContent.includes("Nexus Search"),
    );
    expect(entry?.getAttribute("aria-disabled")).toBe("true");
    expect(entry?.textContent).toContain("Przerwa techniczna");
  });
});

describe("nexus-shell: dane, błędy i offline", () => {
  async function withSource(fetchMock: typeof fetch, attributes: Record<string, unknown> = {}) {
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const el = await mountElement<NexusShellElement>(
      "nexus-shell",
      { dataSource, ...attributes },
      { "current-app": "mail" },
    );
    return { el, dataSource };
  }

  it("pobiera kontekst ze źródła danych", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse(freeContext())));
    const { el } = await withSource(fetchMock);
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/mail/v1/shell/context");
  });

  it("błąd bez pamięci: komunikat i przycisk ponowienia, zdarzenie nexus-shell-error", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.reject(new TypeError("sieć")));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const el = document.createElement("nexus-shell");
    el.setAttribute("current-app", "mail");
    const errors = listen(el, "nexus-shell-error");
    Object.assign(el, { dataSource, links: { home: "https://home.danaco-nexus.pl/" } });
    document.body.append(el);
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell").getAttribute("data-status")).toBe("error");
    });
    click(q(el, ".nx-shell__switcher > button"));
    await update(el);
    expect(q(el, ".nx-shell__problem p").textContent).toBe(
      "Nie udało się wczytać listy aplikacji. Spróbuj ponownie.",
    );
    expect(all(el, ".nx-shell__app-name").map((node) => node.textContent)).toEqual(["Nexus Home"]);
    expect(errors.events).toHaveLength(1);
    click(q(el, ".nx-shell__problem nx-button button"));
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(2);
    });
  });

  it("401 zgłasza zdarzenie nexus-session-expired", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse({}, 401)));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const el = document.createElement("nexus-shell");
    el.setAttribute("current-app", "mail");
    const expired = listen(el, "nexus-session-expired");
    el.dataSource = dataSource;
    document.body.append(el);
    await vi.waitFor(async () => {
      await update(el);
      expect(expired.details).toEqual([{ source: "context" }]);
    });
  });

  it("offline: znacznik, nieaktywne wyszukiwanie i powiadomienia", async () => {
    const el = await shell(freeContext(), { status: "offline" });
    expect(q(el, ".nx-shell__offline").textContent).toBe("Bez połączenia");
    expect(q(el, "form[role=search] input").hasAttribute("disabled")).toBe(true);
    expect(
      q(el, "[aria-label='Powiadomienia wymagają połączenia z internetem']").getAttribute(
        "aria-disabled",
      ),
    ).toBe("true");
  });
});

describe("nexus-shell: wyszukiwanie, powiadomienia, konto", () => {
  it("zatwierdzenie pola wysyła nexus-search-submit i nawiguje na adres z {q}", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const el = await shell(freeContext());
    const seen = listen(el, "nexus-search-submit");
    input(q(el, "form[role=search] input", HTMLInputElement), "umowa");
    q(el, "form[role=search]").dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
    expect(seen.details).toEqual([{ query: "umowa" }]);
    expect(assign).toHaveBeenCalledWith("https://search.danaco-nexus.pl/?q=umowa");
  });

  it("skrót / ustawia fokus w polu wyszukiwania", async () => {
    const el = await shell(freeContext());
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
    await vi.waitFor(() => {
      expect(document.activeElement).toBe(q(el, ".nx-shell__search-input"));
    });
  });

  it("przycisk powiadomień przechodzi do centrum powiadomień", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const el = await shell(freeContext());
    click(q(el, "[aria-label^='Powiadomienia']"));
    expect(assign).toHaveBeenCalledWith("https://home.danaco-nexus.pl/notifications");
  });

  async function openAccount(el: NexusShellElement): Promise<void> {
    click(q(el, "[aria-label='Konto: Jan Kowalski']"));
    await update(el);
  }

  it("menu konta zawiera profil, bezpieczeństwo, urządzenia, pomoc, motyw i wylogowanie", async () => {
    const el = await shell(freeContext());
    await openAccount(el);
    const labels = all(el, "[role=menuitem], [role=menuitemradio]").map(
      (node) => node.querySelector(".nx-menu__item-label")?.textContent,
    );
    expect(labels).toEqual([
      "Profil",
      "Bezpieczeństwo",
      "Urządzenia",
      "Pomoc",
      "Zgodny z systemem",
      "Jasny",
      "Ciemny",
      "Wyloguj",
    ]);
    expect(q(el, ".nx-menu__group-label").textContent).toBe("Jan Kowalski · Free");
    expect(q(el, ".nx-menu__item-description").textContent).toBe("jan@nexus.mail.pl");
  });

  it("wybór motywu stosuje go lokalnie i zapisuje przez źródło danych", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse(freeContext()))
      .mockResolvedValueOnce(jsonResponse({ version: 8, theme: "dark", reduced_motion: false }));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const el = await mountElement<NexusShellElement>(
      "nexus-shell",
      { dataSource },
      { "current-app": "mail" },
    );
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    await openAccount(el);
    const changes = listen(el, "nexus-theme-change");
    click(all(el, "[role=menuitemradio]")[2] ?? el);
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(2);
    });
    expect(changes.details).toEqual([{ theme: "dark" }]);
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/mail/v1/shell/preferences");
  });

  it("niepowodzenie zapisu motywu pokazuje komunikat, a motyw lokalny zostaje", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse(freeContext()))
      .mockResolvedValueOnce(jsonResponse({}, 500));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const el = await mountElement<NexusShellElement>(
      "nexus-shell",
      { dataSource },
      { "current-app": "mail" },
    );
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    await openAccount(el);
    click(all(el, "[role=menuitemradio]")[1] ?? el);
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell__notice").textContent).toBe(
        "Nie udało się zapisać motywu. Spróbuj ponownie.",
      );
    });
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
  });

  it("wylogowanie wysyła POST i przechodzi pod adres z odpowiedzi", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse(freeContext()))
      .mockResolvedValueOnce(jsonResponse({ logout_url: "https://id.danaco-nexus.pl/koniec" }));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const el = await mountElement<NexusShellElement>(
      "nexus-shell",
      { dataSource },
      { "current-app": "mail" },
    );
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    await openAccount(el);
    click(all(el, "[role=menuitem]").find((node) => node.textContent.includes("Wyloguj")) ?? el);
    await vi.waitFor(() => {
      expect(assign).toHaveBeenCalledWith("https://id.danaco-nexus.pl/koniec");
    });
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/mail/v1/auth/logout");
  });

  it("wylogowanie w stanie offline pokazuje komunikat, a pozostałe pozycje przechodzą pod adresy z kontekstu", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    vi.stubGlobal("navigator", { onLine: false });
    const el = await shell(freeContext(), { status: "offline" });
    await openAccount(el);
    click(all(el, "[role=menuitem]")[1] ?? el);
    expect(assign).toHaveBeenCalledWith("https://home.danaco-nexus.pl/security");
    await openAccount(el);
    click(all(el, "[role=menuitem]").find((node) => node.textContent.includes("Wyloguj")) ?? el);
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-shell__notice").textContent).toBe(
        "Wylogowanie wymaga połączenia z internetem",
      );
    });
  });

  it("nexus-account-action można anulować", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const el = await shell(freeContext());
    el.addEventListener("nexus-account-action", (event) => {
      event.preventDefault();
    });
    await openAccount(el);
    click(all(el, "[role=menuitem]")[0] ?? el);
    expect(assign).not.toHaveBeenCalled();
  });
});

describe("nexus-shell: banery planu", () => {
  it("problem 402 pokazuje baner premium z przyciskiem i zamknięciem", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const problem = {
      type: "premium-required",
      status: 402,
      service: "agent",
      reason: "plan_without_ai",
      upgrade_url: "https://home.danaco-nexus.pl/premium?from=mail",
    };
    const el = await shell(freeContext(), { problem });
    const upgrades = listen(el, "nexus-premium-upgrade");
    expect(q(el, ".nx-banner[role=status] .nx-banner__title").textContent).toBe(
      "Agent Nexus jest w planach z Agentem Nexus.",
    );
    click(q(el, ".nx-banner__actions nx-button button"));
    expect(upgrades.details[0]).toMatchObject({ reason: "plan_without_ai", service: "agent" });
    expect(assign).toHaveBeenCalledWith("https://home.danaco-nexus.pl/premium?from=mail");
    click(q(el, "[aria-label='Zamknij komunikat']"));
    await update(el);
    expect(el.querySelector(".nx-banner")).toBeNull();
  });

  it("zdarzenie nexus-problem otwiera baner limitu ze zużyciem", async () => {
    const el = await shell(freeContext());
    window.dispatchEvent(
      new CustomEvent("nexus-problem", {
        detail: {
          type: "plan-limit-exceeded",
          status: 429,
          detail: "Wykorzystano limit.",
          used: 3,
          limit: 3,
          unit: "skrzynek",
        },
      }),
    );
    await vi.waitFor(async () => {
      await update(el);
      expect(q(el, ".nx-banner[data-kind='plan-limit'] .nx-banner__title").textContent).toBe(
        "Wykorzystano limit.",
      );
    });
    expect(q(el, "[role=progressbar]").getAttribute("aria-valuenow")).toBe("100");
    expect(q(el, ".nx-banner__actions nx-button").textContent.trim()).toBe("Przejdź na Standard");
  });

  it("samodzielne elementy obsługują warianty page i dialog", async () => {
    const problem = { type: "premium-required", reason: "subscription_ended", service: "ai" };
    const page = await mountElement("nx-premium-required", { problem }, { variant: "page" });
    expect(q(page, ".nx-banner").getAttribute("data-variant")).toBe("page");
    expect(q(page, ".nx-banner").getAttribute("role")).toBeNull();
    expect(q(page, ".nx-banner__title").textContent).toBe(
      "Twój plan wygasł. Twoje dane są zachowane.",
    );
    const wrongKind = await mountElement("nx-plan-limit", { problem });
    expect(wrongKind.querySelector(".nx-banner")).toBeNull();
    const dialog = await mountElement("nx-premium-required", { problem }, { variant: "dialog" });
    expect(dialog.querySelector("[aria-label='Zamknij komunikat']")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
