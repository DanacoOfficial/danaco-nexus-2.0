// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/data-source.test.ts
// Responsibility:   Implements data-source.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import { createShellDataSource } from "../src/core/data-source.ts";
import { DEFAULT_CACHE_KEY } from "../src/core/cache.ts";
import { freeContext, jsonResponse, memoryStorage } from "./support/fixtures.ts";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function setup(
  responses: (() => Response | Promise<Response>)[],
  initial: Record<string, string> = {},
) {
  const storage = memoryStorage(initial);
  const queue = [...responses];
  const fetchMock = vi.fn<typeof fetch>(() => {
    const next = queue.shift();
    if (next === undefined) throw new Error("brak odpowiedzi w kolejce");
    return Promise.resolve(next());
  });
  const source = createShellDataSource({
    currentApp: "mail",
    fetch: fetchMock,
    storage,
    now: () => 1_000_000,
  });
  return { source, fetchMock, storage };
}

function urlOf(call: unknown[]): string {
  return call[0] as string;
}

describe("createShellDataSource: trasy i nagłówki", () => {
  it("pobiera kontekst z domyślnej trasy aplikacji z ciasteczkiem tego samego pochodzenia", async () => {
    const { source, fetchMock } = setup([() => jsonResponse(freeContext())]);
    const state = await source.loadContext();
    expect(state.status).toBe("ready");
    expect(urlOf(fetchMock.mock.calls[0] ?? [])).toBe("/api/mail/v1/shell/context");
    const init = fetchMock.mock.calls[0]?.[1];
    expect(init?.credentials).toBe("same-origin");
    expect(init?.headers).toEqual({ Accept: "application/json" });
  });

  it("dla aplikacji home używa trasy home", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse(freeContext())));
    const source = createShellDataSource({
      currentApp: "home",
      fetch: fetchMock,
      storage: null,
    });
    await source.loadContext();
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/home/v1/shell/context");
    expect(source.preferencesUrl).toBe("/api/home/v1/shell/preferences");
  });

  it("nie wysyła nagłówka Authorization w żadnym żądaniu", async () => {
    const { source, fetchMock } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse({ version: 8, theme: "dark", reduced_motion: false }),
      () => jsonResponse({}),
    ]);
    await source.loadContext();
    await source.savePreferences({ theme: "dark" });
    await source.logout();
    for (const call of fetchMock.mock.calls) {
      const headers = (call[1]?.headers ?? {}) as Record<string, string>;
      expect(Object.keys(headers).map((name) => name.toLowerCase())).not.toContain("authorization");
    }
  });

  it("odrzuca odpowiedź bez wersji kontekstu jako błąd", async () => {
    const { source } = setup([() => jsonResponse({ context_version: 2 })]);
    expect((await source.loadContext()).status).toBe("error");
  });

  it("łączy równoległe wywołania w jedno żądanie", async () => {
    const { source, fetchMock } = setup([() => jsonResponse(freeContext())]);
    await Promise.all([source.loadContext(), source.loadContext()]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});

describe("createShellDataSource: stany", () => {
  it("zapisuje pamięć podręczną bez adresu e-mail i awatara", async () => {
    const { source, storage } = setup([() => jsonResponse(freeContext())]);
    await source.loadContext();
    const raw = storage.data.get(DEFAULT_CACHE_KEY) ?? "";
    expect(raw).not.toContain("jan@nexus.mail.pl");
    expect(raw).not.toContain("picture_url");
    expect(JSON.parse(raw)).toMatchObject({ user: { name: "Jan Kowalski", initials: "JK" } });
  });

  it("błąd sieci z pamięcią podręczną daje stan offline", async () => {
    const first = setup([() => jsonResponse(freeContext())]);
    await first.source.loadContext();
    const second = setup(
      [() => Promise.reject(new TypeError("sieć"))] as never,
      Object.fromEntries(first.storage.data),
    );
    const state = await second.source.loadContext();
    expect(state.status).toBe("offline");
    expect(state.cached?.user.name).toBe("Jan Kowalski");
  });

  it("błąd sieci bez pamięci podręcznej daje stan error", async () => {
    const { source } = setup([() => Promise.reject(new TypeError("sieć"))] as never);
    expect((await source.loadContext()).status).toBe("error");
  });

  it("odpowiedź 500 zapisuje problem, a bez pamięci daje error", async () => {
    const { source } = setup([() => jsonResponse({ type: "internal-error" }, 500)]);
    const state = await source.loadContext();
    expect(state.status).toBe("error");
    expect(state.problem?.type).toBe("internal-error");
  });

  it("przy navigator.onLine === false nie wysyła żądania", async () => {
    vi.stubGlobal("navigator", { onLine: false });
    const { source, fetchMock } = setup([]);
    expect((await source.loadContext()).status).toBe("error");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("401 czyści pamięć podręczną i zgłasza wygaśnięcie sesji", async () => {
    const first = setup([() => jsonResponse(freeContext())]);
    await first.source.loadContext();
    const second = setup([() => jsonResponse({}, 401)], Object.fromEntries(first.storage.data));
    const state = await second.source.loadContext();
    expect(state.sessionExpired).toBe("context");
    expect(state.cached).toBeNull();
    expect(second.storage.data.has(DEFAULT_CACHE_KEY)).toBe(false);
  });

  it("ignoruje przeterminowaną pamięć podręczną", () => {
    const old = JSON.stringify({
      version: 1,
      fetchedAt: 1,
      registry_version: "x",
      apps: [],
      user: { name: "A", initials: "A" },
      plan: "free",
      services: [],
    });
    const source = createShellDataSource({
      currentApp: "mail",
      storage: memoryStorage({ [DEFAULT_CACHE_KEY]: old }),
      now: () => 100_000_000,
    });
    expect(source.getState().cached).toBeNull();
  });

  it("odświeża dane po powrocie do karty, gdy są starsze niż próg", async () => {
    let clock = 1_000_000;
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse(freeContext())));
    const source = createShellDataSource({
      currentApp: "mail",
      fetch: fetchMock,
      storage: null,
      now: () => clock,
    });
    const unsubscribe = source.subscribe(() => undefined);
    await source.loadContext();
    clock += 30_000;
    document.dispatchEvent(new Event("visibilitychange"));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    clock += 31_000;
    document.dispatchEvent(new Event("visibilitychange"));
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(2);
    });
    unsubscribe();
    clock += 120_000;
    document.dispatchEvent(new Event("visibilitychange"));
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("pobiera ponownie po powrocie sieci i schodzi do offline po jej utracie", async () => {
    const { source, fetchMock } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse(freeContext()),
    ]);
    source.subscribe(() => undefined);
    await source.loadContext();
    window.dispatchEvent(new Event("offline"));
    expect(source.getState().status).toBe("offline");
    window.dispatchEvent(new Event("online"));
    await vi.waitFor(() => {
      expect(source.getState().status).toBe("ready");
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});

describe("createShellDataSource: zapis motywu i wylogowanie", () => {
  it("PATCH niesie nagłówek CSRF i If-Match z wersją preferencji", async () => {
    const { source, fetchMock } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse({ version: 8, theme: "dark", reduced_motion: false }),
    ]);
    await source.loadContext();
    const result = await source.savePreferences({ theme: "dark" });
    expect(result).toMatchObject({ ok: true });
    const init = fetchMock.mock.calls[1]?.[1];
    expect(init?.method).toBe("PATCH");
    expect(init?.headers).toMatchObject({ "X-Nexus-Request": "1", "If-Match": '"7"' });
    expect(init?.body).toBe(JSON.stringify({ theme: "dark" }));
    expect(source.getState().context?.preferences).toMatchObject({ version: 8, theme: "dark" });
  });

  it("po 412 pobiera kontekst i ponawia zapis raz", async () => {
    const { source, fetchMock } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse({ type: "precondition-failed" }, 412),
      () =>
        jsonResponse(freeContext({ preferences: { ...freeContext().preferences, version: 9 } })),
      () => jsonResponse({ version: 10, theme: "light", reduced_motion: false }),
    ]);
    await source.loadContext();
    const result = await source.savePreferences({ theme: "light" });
    expect(result.ok).toBe(true);
    expect(fetchMock.mock.calls[3]?.[1]?.headers).toMatchObject({ "If-Match": '"9"' });
  });

  it("drugie 412 kończy zapis jako konflikt", async () => {
    const { source } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse({}, 412),
      () => jsonResponse(freeContext()),
      () => jsonResponse({}, 412),
      () => jsonResponse(freeContext()),
    ]);
    await source.loadContext();
    expect(await source.savePreferences({ theme: "dark" })).toEqual({
      ok: false,
      reason: "conflict",
    });
  });

  it("zapis zwraca wygaśnięcie sesji przy 401, błąd przy 500 i błędzie sieci", async () => {
    const { source } = setup([
      () => jsonResponse({}, 401),
      () => jsonResponse({}, 500),
      () => Promise.reject(new TypeError("sieć")),
    ] as never);
    expect(await source.savePreferences({ theme: "dark" })).toEqual({
      ok: false,
      reason: "expired",
    });
    expect(source.getState().sessionExpired).toBe("preferences");
    expect(await source.savePreferences({ theme: "dark" })).toEqual({ ok: false, reason: "error" });
    expect(await source.savePreferences({ theme: "dark" })).toEqual({ ok: false, reason: "error" });
  });

  it("zapis offline nie wysyła żądania", async () => {
    vi.stubGlobal("navigator", { onLine: false });
    const { source, fetchMock } = setup([]);
    expect(await source.savePreferences({ theme: "dark" })).toEqual({
      ok: false,
      reason: "offline",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("wylogowanie wysyła POST na links.logout, czyści pamięć i zwraca adres z odpowiedzi", async () => {
    const { source, fetchMock, storage } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse({ logout_url: "https://id.danaco-nexus.pl/koniec" }),
    ]);
    await source.loadContext();
    const result = await source.logout();
    expect(result).toEqual({ ok: true, redirectUrl: "https://id.danaco-nexus.pl/koniec" });
    expect(urlOf(fetchMock.mock.calls[1] ?? [])).toBe("/api/mail/v1/auth/logout");
    expect(fetchMock.mock.calls[1]?.[1]?.method).toBe("POST");
    expect(storage.data.has(DEFAULT_CACHE_KEY)).toBe(false);
  });

  it("odrzuca niebezpieczny adres wylogowania i wraca na stronę główną", async () => {
    const { source } = setup([
      () => jsonResponse(freeContext()),
      () => jsonResponse({ logout_url: "javascript:alert(1)" }),
    ]);
    await source.loadContext();
    expect(await source.logout()).toEqual({
      ok: true,
      redirectUrl: "https://home.danaco-nexus.pl/",
    });
  });

  it("wylogowanie bez połączenia i przy błędzie nie czyści sesji", async () => {
    const seeded = setup([() => jsonResponse(freeContext())]);
    await seeded.source.loadContext();
    const offline = setup(
      [() => Promise.reject(new TypeError("sieć"))] as never,
      Object.fromEntries(seeded.storage.data),
    );
    await offline.source.loadContext();
    expect(await offline.source.logout()).toEqual({ ok: false, reason: "offline" });
    const failing = setup([() => Promise.reject(new TypeError("sieć"))] as never);
    expect(await failing.source.logout()).toEqual({ ok: false, reason: "error" });
    const serverError = setup([() => jsonResponse({ type: "internal-error" }, 500)]);
    expect(await serverError.source.logout()).toEqual({ ok: false, reason: "error" });
  });

  it("używa trasy wylogowania z opcji", async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(jsonResponse({})));
    const source = createShellDataSource({
      currentApp: "mail",
      logoutUrl: "/api/mail/v1/auth/sign-out",
      fetch: fetchMock,
      storage: null,
    });
    await source.logout();
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/mail/v1/auth/sign-out");
    expect(createShellDataSource({ currentApp: "one", storage: null }).logoutUrl()).toBe(
      "/api/one/v1/auth/logout",
    );
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
