// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/misc.test.ts
// Responsibility:   Implements misc.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { describe, expect, it, vi } from "vitest";
import {
  cachedApps,
  readCache,
  writeCache,
  clearCache,
  browserStorage,
  CACHE_MAX_AGE_MS,
} from "../src/core/cache.ts";
import { parseShellContext } from "../src/core/context.ts";
import {
  focusMain,
  focusableIn,
  isCompactViewport,
  listenDismiss,
  matchesSearchShortcut,
  trapTab,
  watchCompact,
} from "../src/core/dom.ts";
import { dispatchShellEvent, SHELL_EVENT } from "../src/core/events.ts";
import { openResultStream, type ResultSource } from "../src/core/result-stream.ts";
import { getShellSnapshot, publishShell, subscribeShell } from "../src/core/store.ts";
import {
  isSafeAbsoluteUrl,
  isSameOriginPath,
  safeNavigationUrl,
  withQueryParam,
} from "../src/core/urls.ts";
import { format, pl } from "../src/messages/index.ts";
import { freeContext, memoryStorage } from "./support/fixtures.ts";

describe("urls", () => {
  it("przyjmuje https i ścieżki tego samego pochodzenia, odrzuca resztę", () => {
    expect(isSafeAbsoluteUrl("https://a.example/x")).toBe(true);
    expect(isSafeAbsoluteUrl("http://a.example/")).toBe(false);
    expect(isSafeAbsoluteUrl("javascript:alert(1)")).toBe(false);
    expect(isSafeAbsoluteUrl("niepoprawny")).toBe(false);
    expect(isSafeAbsoluteUrl(42)).toBe(false);
    expect(isSafeAbsoluteUrl("http://localhost:3000/", { allowLocalhost: true })).toBe(true);
    expect(isSafeAbsoluteUrl("http://obcy.example/", { allowLocalhost: true })).toBe(false);
    expect(isSameOriginPath("/api/mail/v1/x")).toBe(true);
    expect(isSameOriginPath("//obcy.example")).toBe(false);
    expect(isSameOriginPath("/\\obcy")).toBe(false);
    expect(safeNavigationUrl("/a")).toBe("/a");
    expect(safeNavigationUrl("data:text/html,x")).toBeNull();
  });

  it("withQueryParam zastępuje parametr i zachowuje pozostałe oraz postać adresu", () => {
    expect(withQueryParam("https://h.example/premium?from=shell&x=1", "from", "a.b")).toBe(
      "https://h.example/premium?from=a.b&x=1",
    );
    expect(withQueryParam("/premium?x=1#k", "from", "a")).toBe("/premium?x=1&from=a#k");
  });
});

describe("pamięć podręczna", () => {
  it("odczyt zwraca zapisane dane, a uszkodzony wpis usuwa", () => {
    const storage = memoryStorage();
    writeCache(storage, "k", freeContext(), 1000);
    expect(readCache(storage, "k", 2000)?.plan).toBe("free");
    expect(cachedApps(readCache(storage, "k", 2000))).toHaveLength(4);
    expect(cachedApps(null)).toEqual([]);
    storage.setItem("k", "{zepsute");
    expect(readCache(storage, "k", 2000)).toBeNull();
    expect(storage.data.has("k")).toBe(false);
    storage.setItem("k", JSON.stringify({ version: 1 }));
    expect(readCache(storage, "k", 2000)).toBeNull();
    writeCache(storage, "k", freeContext(), 1000);
    expect(readCache(storage, "k", 1000 + CACHE_MAX_AGE_MS + 1)).toBeNull();
    writeCache(storage, "k", freeContext(), 5000);
    expect(readCache(storage, "k", 1000)).toBeNull();
  });

  it("nie zgłasza wyjątków przy zablokowanym magazynie", () => {
    const broken = {
      getItem: () => {
        throw new Error("x");
      },
      setItem: () => {
        throw new Error("x");
      },
      removeItem: () => {
        throw new Error("x");
      },
    };
    expect(() => {
      writeCache(broken, "k", freeContext(), 1);
    }).not.toThrow();
    expect(() => {
      clearCache(broken, "k");
    }).not.toThrow();
    expect(readCache(broken, "k", 1)).toBeNull();
    expect(readCache(null, "k", 1)).toBeNull();
    expect(browserStorage()).not.toBeNull();
  });
});

describe("parseShellContext", () => {
  it("pomija wpisy rejestru z adresem innym niż https, a resztę zostawia", () => {
    const context = freeContext();
    const raw = {
      ...context,
      apps: [...context.apps, { ...context.apps[1], id: "zly", url: "javascript:alert(1)" }],
    };
    const parsed = parseShellContext(raw);
    expect(parsed?.apps.map((app) => app.id)).not.toContain("zly");
    expect(parsed?.apps).toHaveLength(context.apps.length);
  });

  it("odrzuca dokumenty niezgodne z kontraktem", () => {
    expect(parseShellContext(null)).toBeNull();
    expect(parseShellContext([])).toBeNull();
    expect(parseShellContext({ ...freeContext(), context_version: 2 })).toBeNull();
    expect(
      parseShellContext({
        ...freeContext(),
        links: { ...freeContext().links, logout: "https://obcy.example/wyloguj" },
      }),
    ).toBeNull();
    expect(parseShellContext({ ...freeContext(), services: "agent" })).toBeNull();
    expect(parseShellContext({ ...freeContext(), user: { name: 1 } })).toBeNull();
    expect(parseShellContext({ ...freeContext(), extensions: "x" })?.extensions).toEqual([]);
  });
});

describe("dom", () => {
  it("rozpoznaje skrót wyszukiwania tylko poza polami tekstowymi", () => {
    const body = document.body;
    const make = (init: KeyboardEventInit) => new KeyboardEvent("keydown", init);
    expect(matchesSearchShortcut(make({ key: "/" }), "/")).toBe(true);
    expect(matchesSearchShortcut(make({ key: "/", ctrlKey: true }), "/")).toBe(false);
    expect(matchesSearchShortcut(make({ key: "a" }), "/")).toBe(false);
    expect(matchesSearchShortcut(make({ key: "/" }), "")).toBe(false);
    const input = document.createElement("input");
    body.append(input);
    const event = make({ key: "/", bubbles: true });
    input.dispatchEvent(event);
    expect(matchesSearchShortcut(event, "/")).toBe(false);
    const fromDiv = make({ key: "/", bubbles: true });
    body.dispatchEvent(fromDiv);
    expect(matchesSearchShortcut(fromDiv, "/")).toBe(true);
    input.remove();
  });

  it("zamyka okno po Esc i kliknięciu poza nim, a Tab zawija fokus", () => {
    const root = document.createElement("div");
    root.innerHTML = '<button id="a">a</button><button id="b">b</button>';
    const outside = document.createElement("button");
    document.body.append(root, outside);
    const close = vi.fn();
    const stop = listenDismiss(root, close);
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    outside.dispatchEvent(new Event("pointerdown", { bubbles: true }));
    root.querySelector("#a")?.dispatchEvent(new Event("pointerdown", { bubbles: true }));
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "a" }));
    expect(close).toHaveBeenCalledTimes(2);
    stop();
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    expect(close).toHaveBeenCalledTimes(2);

    const [first, last] = focusableIn(root);
    last?.focus();
    const forward = new KeyboardEvent("keydown", { key: "Tab", cancelable: true });
    trapTab(forward, root);
    expect(forward.defaultPrevented).toBe(true);
    expect(document.activeElement).toBe(first);
    const backward = new KeyboardEvent("keydown", { key: "Tab", shiftKey: true, cancelable: true });
    trapTab(backward, root);
    expect(document.activeElement).toBe(last);
    const middle = new KeyboardEvent("keydown", { key: "Tab", cancelable: true });
    root.append(document.createElement("a"));
    trapTab(new KeyboardEvent("keydown", { key: "x" }), root);
    trapTab(middle, document.createElement("div"));
    expect(middle.defaultPrevented).toBe(false);
    root.remove();
    outside.remove();
  });

  it("przenosi fokus na treść główną i ustawia tabindex", () => {
    const main = document.createElement("main");
    main.id = "content";
    document.body.append(main);
    focusMain(document, "content");
    expect(document.activeElement).toBe(main);
    expect(main.getAttribute("tabindex")).toBe("-1");
    focusMain(document, "brak");
    main.remove();
  });

  it("obserwuje układ wąski przez matchMedia", () => {
    expect(isCompactViewport()).toBe(false);
    const listeners = new Set<(event: MediaQueryListEvent) => void>();
    vi.stubGlobal("matchMedia", () => ({
      matches: true,
      addEventListener: (_: string, listener: (event: MediaQueryListEvent) => void) =>
        listeners.add(listener),
      removeEventListener: (_: string, listener: (event: MediaQueryListEvent) => void) =>
        listeners.delete(listener),
    }));
    expect(isCompactViewport()).toBe(true);
    const seen: boolean[] = [];
    const stop = watchCompact((compact) => seen.push(compact));
    for (const listener of listeners) listener({ matches: false } as MediaQueryListEvent);
    expect(seen).toEqual([false]);
    stop();
    expect(listeners.size).toBe(0);
    vi.stubGlobal("matchMedia", undefined);
    const stopWithoutMedia = watchCompact(() => undefined);
    expect(() => {
      stopWithoutMedia();
    }).not.toThrow();
    vi.unstubAllGlobals();
  });
});

describe("zdarzenia, magazyn i słownik", () => {
  it("dispatchShellEvent tworzy zdarzenie bąbelkujące, przechodzące przez cień i anulowalne", () => {
    const element = document.createElement("div");
    const seen: CustomEvent[] = [];
    element.addEventListener(SHELL_EVENT.appSwitch, (event) => {
      seen.push(event as CustomEvent);
      event.preventDefault();
    });
    const event = dispatchShellEvent(element, "nexus-app-switch", {
      from: "mail",
      to: "home",
      url: "https://h/",
    });
    expect(event.bubbles && event.composed && event.cancelable).toBe(true);
    expect(event.defaultPrevented).toBe(true);
    expect(seen).toHaveLength(1);
    expect(
      dispatchShellEvent(element, "nexus-theme-change", { theme: "dark" }, false).cancelable,
    ).toBe(false);
  });

  it("magazyn powłoki powiadamia tylko przy zmianie", () => {
    const listener = vi.fn();
    const stop = subscribeShell(listener);
    const context = freeContext();
    publishShell({ currentApp: "mail", context });
    publishShell({ currentApp: "mail", context });
    expect(listener).toHaveBeenCalledTimes(1);
    expect(getShellSnapshot().currentApp).toBe("mail");
    stop();
    publishShell({ currentApp: null, context: null });
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("format podstawia wartości i zostawia brakujące", () => {
    expect(format("a {x} b {y}", { x: 1 })).toBe("a 1 b {y}");
    expect(pl.shell.skipToContent).toBe("Przejdź do treści");
  });
});

describe("openResultStream", () => {
  function fakeSource() {
    const handlers = new Map<string, (event: MessageEvent<string>) => void>();
    const close = vi.fn();
    const source: ResultSource = {
      addEventListener: (type, listener) => void handlers.set(type, listener),
      close,
      onerror: null,
    };
    return {
      source,
      close,
      emit: (type: string, data: string) => handlers.get(type)?.({ data } as MessageEvent<string>),
    };
  }

  it("składa tekst z delta, zastępuje go result i kończy na done", () => {
    const fake = fakeSource();
    const states: string[] = [];
    openResultStream(
      "https://a/e",
      (state) => states.push(`${state.status}:${state.text}`),
      () => fake.source,
    );
    fake.emit("delta", JSON.stringify({ text: "Ala " }));
    fake.emit("delta", JSON.stringify("ma "));
    fake.emit("delta", "kota");
    fake.emit("delta", JSON.stringify({ inne: 1 }));
    fake.emit("result", JSON.stringify({ text: "Całość" }));
    fake.emit("done", "");
    expect(states).toEqual([
      "running:Ala ",
      "running:Ala ma ",
      "running:Ala ma kota",
      "running:Ala ma kota",
      "running:Całość",
      "done:Całość",
    ]);
    expect(fake.close).toHaveBeenCalled();
  });

  it("błąd strumienia kończy niepowodzeniem i można go zamknąć z zewnątrz", () => {
    const fake = fakeSource();
    const onChange = vi.fn();
    const close = openResultStream("https://a/e", onChange, () => fake.source);
    fake.source.onerror?.(new Event("error"));
    expect(onChange).toHaveBeenLastCalledWith({ status: "failed", text: "" });
    fake.source.onerror?.(new Event("error"));
    expect(onChange).toHaveBeenCalledTimes(1);
    fake.emit("error", "");
    close();
    expect(fake.close).toHaveBeenCalledTimes(3);
  });

  it("gdy EventSource nie istnieje, kończy niepowodzeniem bez wyjątku", () => {
    const onChange = vi.fn();
    const stop = openResultStream("https://a/e", onChange);
    expect(onChange).toHaveBeenCalledWith({ status: "failed", text: "" });
    expect(() => {
      stop();
    }).not.toThrow();
  });

  it("domyślnie używa EventSource z poświadczeniami", () => {
    const created: unknown[] = [];
    class FakeEventSource {
      onerror: null = null;
      constructor(url: string, init: { withCredentials: boolean }) {
        created.push([url, init]);
      }
      addEventListener(): void {}
      close(): void {}
    }
    vi.stubGlobal("EventSource", FakeEventSource);
    openResultStream("https://a/e", () => undefined);
    expect(created).toEqual([["https://a/e", { withCredentials: true }]]);
    vi.unstubAllGlobals();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
