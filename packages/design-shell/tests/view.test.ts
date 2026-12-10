// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/view.test.ts
// Responsibility:   Implements view.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { buildShellView, searchTarget } from "../src/core/view.ts";
import { cacheFromContext } from "../src/core/cache.ts";
import type { ShellState } from "../src/core/types.ts";
import { freeContext, premiumContext } from "./support/fixtures.ts";

function state(partial: Partial<ShellState>): ShellState {
  return {
    status: "ready",
    context: null,
    cached: null,
    problem: null,
    sessionExpired: null,
    fetchedAt: null,
    ...partial,
  };
}

describe("buildShellView", () => {
  it("konto Free: aplikacje własne i jedna pozycja Nexus Premium, bez zablokowanych", () => {
    const view = buildShellView("mail", state({ context: freeContext() }));
    expect(view.ownApps.map((app) => app.id)).toEqual(["home", "mail", "search"]);
    expect(view.premiumApps).toEqual([]);
    expect(view.premiumEntry).toBe(true);
    expect(view.agentVisible).toBe(false);
    expect(view.productName).toBe("Nexus Mail");
    expect(view.planLabel).toBe("Free");
    expect(view.searchUrl).toBe("https://search.danaco-nexus.pl/?q={q}");
  });

  it("konto Premium: sekcja usług Premium i widoczny punkt Agenta", () => {
    const view = buildShellView("mail", state({ context: premiumContext() }));
    expect(view.premiumApps.map((app) => app.id)).toEqual(["agent"]);
    expect(view.premiumEntry).toBe(false);
    expect(view.agentVisible).toBe(true);
  });

  it("pomija aplikacje planowane i ukryte, a przerwę techniczną zostawia", () => {
    const context = freeContext();
    context.apps = context.apps.map((app) =>
      app.id === "search"
        ? { ...app, status: "planned" as const }
        : app.id === "mail"
          ? { ...app, state: "maintenance" as const }
          : app,
    );
    const view = buildShellView("mail", state({ context }));
    expect(view.ownApps.map((app) => app.id)).toEqual(["home", "mail"]);
  });

  it("z pamięci podręcznej pokazuje nazwę i inicjały, bez e-maila", () => {
    const cached = cacheFromContext(premiumContext(), 1);
    const view = buildShellView("mail", state({ status: "offline", cached }));
    expect(view.offline).toBe(true);
    expect(view.user).toEqual({
      name: "Jan Kowalski",
      initials: "JK",
      email: null,
      pictureUrl: null,
    });
    expect(view.agentVisible).toBe(true);
    expect(view.links).toEqual({});
  });

  it("błąd bez pamięci: lista nieudana, a przy podanym links.home tylko Nexus Home", () => {
    const failed = buildShellView("mail", state({ status: "error" }));
    expect(failed.listFailed).toBe(true);
    expect(failed.ownApps).toEqual([]);
    expect(failed.productName).toBe("Nexus Mail");
    const withHome = buildShellView("mail", state({ status: "error" }), {
      links: { home: "https://home.danaco-nexus.pl/" },
    });
    expect(withHome.ownApps.map((app) => app.id)).toEqual(["home"]);
    expect(buildShellView("inna", state({ status: "error" })).productName).toBe("inna");
    expect(buildShellView("chat", state({ status: "error" })).productName).toBe("Nexus Chat");
    expect(buildShellView("cloud", state({ status: "error" })).productName).toBe("Nexus Cloud");
    expect(buildShellView("agent", state({ status: "error" })).productName).toBe("Nexus Agent");
  });

  it("nadpisania aplikacji mają pierwszeństwo przed kontekstem", () => {
    const view = buildShellView("mail", state({ context: freeContext() }), {
      unreadCount: null,
      theme: "dark",
      status: "loading",
      searchUrl: "https://s.example/?q={q}",
      links: { help: "https://pomoc.example/" },
    });
    expect(view).toMatchObject({ unreadCount: null, theme: "dark", status: "loading" });
    expect(view.links.help).toBe("https://pomoc.example/");
    expect(view.searchUrl).toBe("https://s.example/?q={q}");
    const fromProp = buildShellView("mail", state({}), { context: premiumContext() });
    expect(fromProp.status).toBe("ready");
    expect(fromProp.user?.email).toBe("jan@nexus.mail.pl");
  });

  it("nie ma wyszukiwania, gdy brak aplikacji search i szablonu", () => {
    const context = freeContext();
    context.apps = context.apps.filter((app) => app.id !== "search");
    expect(buildShellView("mail", state({ context })).searchUrl).toBeNull();
  });
});

describe("searchTarget", () => {
  it("koduje zapytanie i odrzuca szablon bez {q} albo niebezpieczny", () => {
    expect(searchTarget("https://s.example/?q={q}", "zażółć gęślą")).toBe(
      "https://s.example/?q=za%C5%BC%C3%B3%C5%82%C4%87%20g%C4%99%C5%9Bl%C4%85",
    );
    expect(searchTarget("https://s.example/", "a")).toBeNull();
    expect(searchTarget(null, "a")).toBeNull();
    expect(searchTarget("javascript:{q}", "a")).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
