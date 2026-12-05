// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/theme.test.ts
// Responsibility:   Implements theme.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  applyReducedMotion,
  applyTheme,
  broadcastTheme,
  isThemePreference,
  PREFERENCES_KEY,
  readStoredTheme,
  resolveTheme,
  watchSystemTheme,
  watchThemeBroadcast,
} from "../src/theme/index.ts";

const bootSource = readFileSync(
  join(dirname(fileURLToPath(import.meta.url)), "../src/theme-boot.js"),
  "utf8",
);

function stubSystem(dark: boolean) {
  const listeners = new Set<() => void>();
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("dark") ? dark : false,
    addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
  }));
  return listeners;
}

afterEach(() => {
  vi.unstubAllGlobals();
  document.documentElement.removeAttribute("data-theme");
  document.documentElement.removeAttribute("data-reduced-motion");
  document.head.replaceChildren();
  localStorage.clear();
});

describe("applyTheme", () => {
  it("light i dark ustawiają data-theme i meta theme-color", () => {
    expect(applyTheme("dark")).toBe("dark");
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')?.content).toBe(
      "#0D0F17",
    );
    applyTheme("light");
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
    expect(document.querySelectorAll('meta[name="theme-color"]')).toHaveLength(1);
    expect(document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')?.content).toBe(
      "#F9FAFE",
    );
  });

  it("system zdejmuje data-theme i wylicza motyw z ustawienia systemu", () => {
    stubSystem(true);
    applyTheme("light");
    expect(applyTheme("system")).toBe("dark");
    expect(document.documentElement.hasAttribute("data-theme")).toBe(false);
    expect(document.documentElement.dataset["themePreference"]).toBe("system");
  });

  it("resolveTheme działa bez matchMedia", () => {
    expect(resolveTheme("system")).toBe("light");
    expect(resolveTheme("dark")).toBe("dark");
    expect(resolveTheme("system", true)).toBe("dark");
  });

  it("applyReducedMotion zapisuje wartość logiczną", () => {
    applyReducedMotion(true);
    expect(document.documentElement.getAttribute("data-reduced-motion")).toBe("true");
  });

  it("watchSystemTheme przelicza motyw tylko przy preferencji system", () => {
    const listeners = stubSystem(false);
    let preference: "system" | "light" = "system";
    const stop = watchSystemTheme(() => preference);
    for (const listener of listeners) listener();
    expect(document.documentElement.dataset["themePreference"]).toBe("system");
    document.documentElement.dataset["themePreference"] = "x";
    preference = "light";
    for (const listener of listeners) listener();
    expect(document.documentElement.dataset["themePreference"]).toBe("x");
    stop();
    expect(listeners.size).toBe(0);
    vi.stubGlobal("matchMedia", undefined);
    const stopWithoutMedia = watchSystemTheme(() => "system");
    expect(() => {
      stopWithoutMedia();
    }).not.toThrow();
  });
});

describe("readStoredTheme i isThemePreference", () => {
  it("czyta motyw z nexus:preferences, a przy błędach zwraca system", () => {
    expect(readStoredTheme()).toBe("system");
    localStorage.setItem(PREFERENCES_KEY, JSON.stringify({ theme: "dark" }));
    expect(readStoredTheme()).toBe("dark");
    localStorage.setItem(PREFERENCES_KEY, JSON.stringify({ theme: "fioletowy" }));
    expect(readStoredTheme()).toBe("system");
    localStorage.setItem(PREFERENCES_KEY, "{nie json");
    expect(readStoredTheme()).toBe("system");
    expect(readStoredTheme(null)).toBe("system");
    expect(isThemePreference("light")).toBe(true);
    expect(isThemePreference("amoled")).toBe(false);
  });
});

describe("theme-boot.js", () => {
  function runBoot(storage: unknown = localStorage): void {
    runInNewContext(bootSource, { document, localStorage: storage });
  }

  it("ustawia data-theme i data-reduced-motion z zapisanych preferencji", () => {
    localStorage.setItem(PREFERENCES_KEY, JSON.stringify({ theme: "dark", reduced_motion: true }));
    runBoot();
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(document.documentElement.getAttribute("data-reduced-motion")).toBe("true");
  });

  it("przy motywie system i braku zapisu zostawia atrybuty bez zmian", () => {
    runBoot();
    expect(document.documentElement.hasAttribute("data-theme")).toBe(false);
    localStorage.setItem(PREFERENCES_KEY, JSON.stringify({ theme: "system" }));
    runBoot();
    expect(document.documentElement.hasAttribute("data-theme")).toBe(false);
  });

  it("przy błędzie dostępu do magazynu zostaje motyw systemu i nie zgłasza wyjątku", () => {
    document.documentElement.setAttribute("data-theme", "dark");
    const blocked = {
      getItem: () => {
        throw new Error("zablokowany");
      },
    };
    expect(() => {
      runBoot(blocked);
    }).not.toThrow();
    expect(document.documentElement.hasAttribute("data-theme")).toBe(false);
  });

  it("zgadza się z kodem modułu co do klucza i wartości", () => {
    expect(bootSource).toContain(PREFERENCES_KEY);
    expect(bootSource).not.toMatch(/Authorization|access_token/u);
  });
});

describe("synchronizacja motywu między kartami", () => {
  class FakeChannel {
    static channels: FakeChannel[] = [];
    onmessage: ((event: MessageEvent<unknown>) => void) | null = null;
    closed = false;
    readonly name: string;
    constructor(name: string) {
      this.name = name;
      FakeChannel.channels.push(this);
    }
    postMessage(data: unknown): void {
      for (const other of FakeChannel.channels) {
        if (other !== this && !other.closed && other.name === this.name) {
          other.onmessage?.({ data } as MessageEvent<unknown>);
        }
      }
    }
    close(): void {
      this.closed = true;
    }
  }

  afterEach(() => {
    FakeChannel.channels = [];
  });

  it("rozgłasza motyw na kanale nexus-preferences, a nasłuch przyjmuje tylko poprawną wartość theme", () => {
    vi.stubGlobal("BroadcastChannel", FakeChannel);
    const received: string[] = [];
    const stop = watchThemeBroadcast((theme) => received.push(theme));
    broadcastTheme("dark");
    const sender = new FakeChannel("nexus-preferences");
    sender.postMessage({ theme: "fioletowy" });
    sender.postMessage(null);
    sender.postMessage({ theme: "light", language: "pl" });
    expect(received).toEqual(["dark", "light"]);
    stop();
    expect(FakeChannel.channels[0]?.closed).toBe(true);
  });

  it("bez BroadcastChannel nie zgłasza wyjątków", () => {
    vi.stubGlobal("BroadcastChannel", undefined);
    expect(() => {
      broadcastTheme("dark");
    }).not.toThrow();
    const stop = watchThemeBroadcast(() => undefined);
    expect(() => {
      stop();
    }).not.toThrow();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
