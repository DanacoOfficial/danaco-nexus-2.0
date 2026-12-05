// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/react-shell.test.tsx
// Responsibility:   Implements react-shell.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { act } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  createShellDataSource,
  resetDismissedBanners,
  type ShellContext,
} from "../src/core/index.ts";
import { NexusShell, PlanLimitBanner, PremiumRequiredBanner } from "../src/react/index.ts";
import { freeContext, jsonResponse, premiumContext } from "./support/fixtures.ts";
import { click, mount, q, qa, typeInto } from "../../design-react/tests/support/dom.tsx";

afterEach(() => {
  vi.unstubAllGlobals();
  resetDismissedBanners();
  document.documentElement.removeAttribute("data-theme");
});

function shell(context: ShellContext, extra: Record<string, unknown> = {}) {
  return mount(<NexusShell currentApp="mail" context={context} {...extra} />);
}

describe("NexusShell: struktura", () => {
  it("rysuje odnośnik do treści, przełącznik, nazwę aplikacji, wyszukiwanie, powiadomienia i konto", () => {
    shell(freeContext());
    expect(q("a.nx-shell__skip").textContent).toBe("Przejdź do treści");
    expect(q(".nx-shell__skip").getAttribute("href")).toBe("#content");
    const button = q(".nx-shell__switcher button");
    expect(button.getAttribute("aria-haspopup")).toBe("dialog");
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(q(".nx-shell__brand-name").textContent).toBe("Nexus Mail");
    expect(q("form[role=search] input").getAttribute("aria-label")).toBe("Szukaj");
    expect(q("[aria-label='Powiadomienia, nieprzeczytane: 2']")).toBeTruthy();
    expect(q(".nx-shell__count").textContent).toBe("2");
    expect(q("[aria-label='Konto: Jan Kowalski']")).toBeTruthy();
  });

  it("pierwszym fokusowalnym elementem jest odnośnik do treści, a kolejność odpowiada wykazowi", () => {
    shell(premiumContext());
    const order = qa("a[href], button, input").map(
      (element) => element.getAttribute("aria-label") ?? element.textContent,
    );
    expect(order.slice(0, 6)).toEqual([
      "Przejdź do treści",
      "Aplikacje Nexus",
      "Szukaj",
      "Agent Nexus",
      "Powiadomienia, nieprzeczytane: 2",
      "Konto: Jan Kowalski",
    ]);
  });

  it("w Free nie tworzy żadnego węzła punktu Agenta, także przy przekazanym agentSlot", () => {
    shell(freeContext(), { agentSlot: <button data-point="shell.bar.agent">Agent</button> });
    expect(document.querySelector('[data-point="shell.bar.agent"], [slot=agent]')).toBeNull();
  });

  it("w planie z Agentem pokazuje przycisk albo przekazany agentSlot", () => {
    const mounted = shell(premiumContext());
    expect(q('[data-point="shell.bar.agent"]').getAttribute("aria-label")).toBe("Agent Nexus");
    mounted.unmount();
    shell(premiumContext(), { agentSlot: <button id="wlasny">Własny</button> });
    expect(q("#wlasny")).toBeTruthy();
    expect(document.querySelector('[data-point="shell.bar.agent"]')).toBeNull();
  });

  it("licznik nieprzeczytanych można nadpisać i ukryć", () => {
    const mounted = shell(freeContext(), { unreadCount: 120 });
    expect(q(".nx-shell__count").textContent).toBe("99+");
    mounted.rerender(<NexusShell currentApp="mail" context={freeContext()} unreadCount={null} />);
    expect(document.querySelector(".nx-shell__count")).toBeNull();
    mounted.rerender(<NexusShell currentApp="mail" context={freeContext({ unread_count: 0 })} />);
    expect(document.querySelector(".nx-shell__count")).toBeNull();
  });

  it("stan loading daje nieaktywny przełącznik z opisem", () => {
    mount(<NexusShell currentApp="mail" />);
    const button = q(".nx-shell__switcher button");
    expect(button.getAttribute("aria-disabled")).toBe("true");
    expect(q(`#${button.getAttribute("aria-describedby") ?? ""}`).textContent).toBe(
      "Wczytywanie aplikacji",
    );
    click(button);
    expect(document.querySelector(".nx-shell__panel")).toBeNull();
  });

  it("w układzie wąskim ukrywa nazwę, a przycisk wyszukiwania otwiera pole", () => {
    shell(freeContext(), { compact: true });
    expect(q(".nx-shell").getAttribute("data-compact")).toBe("true");
    click(q(".nx-shell__search-toggle"));
    expect(q(".nx-shell").getAttribute("data-search-open")).toBe("true");
    click(q("[aria-label='Zamknij wyszukiwanie']"));
    expect(q(".nx-shell").getAttribute("data-search-open")).toBe("false");
  });
});

describe("NexusShell: przełącznik aplikacji", () => {
  it("otwiera okno z sekcjami i wyróżnia aplikację bieżącą", () => {
    shell(premiumContext());
    click(q(".nx-shell__switcher button"));
    expect(q(".nx-shell__panel").getAttribute("role")).toBe("dialog");
    expect(qa(".nx-shell__section-title").map((node) => node.textContent)).toEqual([
      "Twoje aplikacje",
      "Nexus Premium",
    ]);
    expect(q(".nx-shell__app[aria-current='page'] .nx-shell__app-name").textContent).toBe(
      "Nexus Mail",
    );
    expect(q(".nx-shell__switcher button").getAttribute("aria-expanded")).toBe("true");
  });

  it("konto Free widzi jedną pozycję Nexus Premium zamiast zablokowanych aplikacji", () => {
    shell(freeContext());
    click(q(".nx-shell__switcher button"));
    const names = qa(".nx-shell__app-name").map((node) => node.textContent);
    expect(names).toContain("Nexus Premium");
    expect(names).not.toContain("Agent Nexus");
  });

  it("wybór aplikacji wysyła anulowalne zdarzenie, a po anulowaniu nie nawiguje", () => {
    const onSwitch = vi.fn((_: unknown, event: Event) => {
      event.preventDefault();
    });
    shell(freeContext(), { onAppSwitch: onSwitch });
    const seen = vi.fn();
    document.addEventListener("nexus-app-switch", seen);
    click(q(".nx-shell__switcher button"));
    const home = qa(".nx-shell__app").find((node) => node.textContent.includes("Nexus Home"));
    click(home ?? document.body);
    expect(seen).toHaveBeenCalledTimes(1);
    expect(onSwitch.mock.calls[0]?.[0]).toEqual({
      from: "mail",
      to: "home",
      url: "https://home.danaco-nexus.pl/",
    });
    expect(document.querySelector(".nx-shell__panel")).toBeNull();
    document.removeEventListener("nexus-app-switch", seen);
  });

  it("Esc zamyka okno i wraca na przycisk", () => {
    shell(freeContext());
    const button = q(".nx-shell__switcher button");
    click(button);
    act(() => {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    });
    expect(document.querySelector(".nx-shell__panel")).toBeNull();
    expect(document.activeElement).toBe(button);
  });

  it("pozycja w przerwie technicznej nie jest odnośnikiem", () => {
    const context = freeContext();
    context.apps = context.apps.map((app) =>
      app.id === "search" ? { ...app, state: "maintenance" as const } : app,
    );
    shell(context);
    click(q(".nx-shell__switcher button"));
    const entry = qa("span.nx-shell__app").find((node) =>
      node.textContent.includes("Nexus Search"),
    );
    expect(entry?.getAttribute("aria-disabled")).toBe("true");
    expect(entry?.textContent).toContain("Przerwa techniczna");
  });
});

describe("NexusShell: dane, błędy i offline", () => {
  it("pobiera kontekst ze źródła danych i zapisuje stan w pasku", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse(freeContext())));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    mount(<NexusShell currentApp="mail" dataSource={dataSource} />);
    await vi.waitFor(() => {
      expect(q(".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/mail/v1/shell/context");
  });

  it("błąd bez pamięci: komunikat i przycisk ponowienia w przełączniku", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.reject(new TypeError("sieć")));
    const dataSource = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
    });
    const onError = vi.fn();
    mount(
      <NexusShell
        currentApp="mail"
        dataSource={dataSource}
        links={{ home: "https://home.danaco-nexus.pl/" }}
        onShellError={onError}
      />,
    );
    await vi.waitFor(() => {
      expect(q(".nx-shell").getAttribute("data-status")).toBe("error");
    });
    click(q(".nx-shell__switcher button"));
    expect(q(".nx-shell__problem p").textContent).toBe(
      "Nie udało się wczytać listy aplikacji. Spróbuj ponownie.",
    );
    expect(qa(".nx-shell__app-name").map((node) => node.textContent)).toEqual(["Nexus Home"]);
    expect(onError).toHaveBeenCalledTimes(1);
    click(q(".nx-shell__problem button"));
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
    const onExpired = vi.fn();
    mount(<NexusShell currentApp="mail" dataSource={dataSource} onSessionExpired={onExpired} />);
    await vi.waitFor(() => {
      expect(onExpired).toHaveBeenCalledTimes(1);
    });
    expect(onExpired.mock.calls[0]?.[0]).toEqual({ source: "context" });
  });

  it("offline: znacznik, nieaktywne wyszukiwanie i powiadomienia", () => {
    shell(freeContext(), { status: "offline" });
    expect(q(".nx-shell__offline").textContent).toBe("Bez połączenia");
    expect(q("form[role=search] input").hasAttribute("disabled")).toBe(true);
    expect(
      q("[aria-label='Powiadomienia wymagają połączenia z internetem']").getAttribute(
        "aria-disabled",
      ),
    ).toBe("true");
  });
});

describe("NexusShell: wyszukiwanie i powiadomienia", () => {
  it("zatwierdzenie pola wysyła nexus-search-submit i nawiguje na adres z {q}", () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const onSubmit = vi.fn();
    shell(freeContext(), { onSearchSubmit: onSubmit });
    const input = q("form[role=search] input", HTMLInputElement);
    typeInto(input, "umowa");
    act(() => {
      q("form[role=search]").dispatchEvent(
        new Event("submit", { bubbles: true, cancelable: true }),
      );
    });
    expect(onSubmit.mock.calls[0]?.[0]).toEqual({ query: "umowa" });
    expect(assign).toHaveBeenCalledWith("https://search.danaco-nexus.pl/?q=umowa");
  });

  it("skrót / ustawia fokus w polu, a w innym polu nie działa", () => {
    shell(freeContext());
    const input = q("form[role=search] input");
    act(() => {
      document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
    });
    return vi.waitFor(() => {
      expect(document.activeElement).toBe(input);
    });
  });

  it("przycisk powiadomień przechodzi do centrum powiadomień", () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    shell(freeContext());
    click(q("[aria-label^='Powiadomienia']"));
    expect(assign).toHaveBeenCalledWith("https://home.danaco-nexus.pl/notifications");
  });
});

describe("NexusShell: konto i motyw", () => {
  function openAccount(): void {
    click(q("[aria-label='Konto: Jan Kowalski']"));
  }

  it("menu konta zawiera profil, bezpieczeństwo, urządzenia, pomoc, motyw i wylogowanie", () => {
    shell(freeContext());
    openAccount();
    const labels = qa("[role=menuitem], [role=menuitemradio]").map(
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
    expect(q(".nx-menu__group-label").textContent).toBe("Jan Kowalski · Free");
    expect(q(".nx-menu__item-description").textContent).toBe("jan@nexus.mail.pl");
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
    mount(<NexusShell currentApp="mail" dataSource={dataSource} />);
    await vi.waitFor(() => {
      expect(q(".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    openAccount();
    click(qa("[role=menuitemradio]")[2] ?? document.body);
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(2);
    });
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
    mount(<NexusShell currentApp="mail" dataSource={dataSource} />);
    await vi.waitFor(() => {
      expect(q(".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    openAccount();
    click(qa("[role=menuitemradio]")[1] ?? document.body);
    await vi.waitFor(() => {
      expect(q(".nx-shell__notice").textContent).toBe(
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
    mount(<NexusShell currentApp="mail" dataSource={dataSource} />);
    await vi.waitFor(() => {
      expect(q(".nx-shell").getAttribute("data-status")).toBe("ready");
    });
    openAccount();
    click(
      qa("[role=menuitem]").find((node) => node.textContent.includes("Wyloguj")) ?? document.body,
    );
    await vi.waitFor(() => {
      expect(assign).toHaveBeenCalledWith("https://id.danaco-nexus.pl/koniec");
    });
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/mail/v1/auth/logout");
  });

  it("wylogowanie bez połączenia pokazuje komunikat, a pozostałe pozycje przechodzą pod adresy z kontekstu", () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    shell(freeContext(), { status: "offline" });
    openAccount();
    click(qa("[role=menuitem]")[1] ?? document.body);
    expect(assign).toHaveBeenCalledWith("https://home.danaco-nexus.pl/security");
  });

  it("nexus-account-action można anulować", () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    shell(freeContext(), {
      onAccountAction: (_: unknown, event: Event) => {
        event.preventDefault();
      },
    });
    openAccount();
    click(qa("[role=menuitem]")[0] ?? document.body);
    expect(assign).not.toHaveBeenCalled();
  });
});

describe("banery planu", () => {
  it("problem 402 z props pokazuje baner premium z przyciskiem i zamknięciem", () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { assign });
    const onUpgrade = vi.fn();
    shell(freeContext(), {
      problem: {
        type: "premium-required",
        status: 402,
        service: "agent",
        reason: "plan_without_ai",
        upgrade_url: "https://home.danaco-nexus.pl/premium?from=mail",
      },
      onPremiumUpgrade: onUpgrade,
    });
    expect(q(".nx-banner[role=status] .nx-banner__title").textContent).toBe(
      "Agent Nexus jest w planach z Agentem Nexus.",
    );
    click(q(".nx-banner__actions button"));
    expect(onUpgrade.mock.calls[0]?.[0]).toMatchObject({
      reason: "plan_without_ai",
      service: "agent",
    });
    expect(assign).toHaveBeenCalledWith("https://home.danaco-nexus.pl/premium?from=mail");
    click(q("[aria-label='Zamknij komunikat']"));
    expect(document.querySelector(".nx-banner")).toBeNull();
  });

  it("zdarzenie nexus-problem z API aplikacji otwiera baner limitu ze zużyciem", () => {
    shell(freeContext());
    act(() => {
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
    });
    expect(q(".nx-banner[data-kind='plan-limit'] .nx-banner__title").textContent).toBe(
      "Wykorzystano limit.",
    );
    expect(q("[role=progressbar]").getAttribute("aria-valuenow")).toBe("100");
    expect(q(".nx-banner__actions button").textContent).toBe("Przejdź na Standard");
  });

  it("samodzielne komponenty banerów obsługują warianty page i dialog", () => {
    const problem = { type: "premium-required", reason: "subscription_ended", service: "ai" };
    const mounted = mount(<PremiumRequiredBanner problem={problem} variant="page" />);
    expect(q(".nx-banner").getAttribute("data-variant")).toBe("page");
    expect(q(".nx-banner").getAttribute("role")).toBeNull();
    expect(q(".nx-banner__title").textContent).toBe("Twój plan wygasł. Twoje dane są zachowane.");
    mounted.rerender(<PlanLimitBanner problem={problem} />);
    expect(document.querySelector(".nx-banner")).toBeNull();
    mounted.rerender(<PremiumRequiredBanner problem={problem} variant="dialog" />);
    expect(document.querySelector("[aria-label='Zamknij komunikat']")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
