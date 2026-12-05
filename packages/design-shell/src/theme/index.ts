// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/theme/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ThemePreference } from "../core/types.ts";

export type ResolvedTheme = "light" | "dark";

/** Klucz z `home.md`: preferencje lokalne; powłoka i skrypt startowy tylko je czytają. */
export const PREFERENCES_KEY = "nexus:preferences";

const THEME_COLOR: Readonly<Record<ResolvedTheme, string>> = {
  light: "#F9FAFE",
  dark: "#0D0F17",
};

export function isThemePreference(value: unknown): value is ThemePreference {
  return value === "system" || value === "light" || value === "dark";
}

function systemPrefersDark(): boolean {
  return typeof matchMedia === "function" && matchMedia("(prefers-color-scheme: dark)").matches;
}

/** `system` zamienia na motyw systemu; pozostałe wartości zwraca bez zmian. */
export function resolveTheme(
  theme: ThemePreference,
  prefersDark: boolean = systemPrefersDark(),
): ResolvedTheme {
  if (theme === "system") return prefersDark ? "dark" : "light";
  return theme;
}

function setThemeColor(doc: Document, resolved: ResolvedTheme): void {
  let meta = doc.querySelector<HTMLMetaElement>('meta[name="theme-color"]');
  if (meta === null) {
    meta = doc.createElement("meta");
    meta.name = "theme-color";
    doc.head.append(meta);
  }
  meta.content = THEME_COLOR[resolved];
}

/**
 * Funkcja jest jedyną implementacją stosowania motywu. Wybór `light` i `dark` ustawia `data-theme`; `system`
 * zdejmuje atrybut, a tokeny zgodnie z `prefers-color-scheme` wybierają wygląd same.
 */
export function applyTheme(theme: ThemePreference, doc: Document = document): ResolvedTheme {
  const resolved = resolveTheme(theme);
  const root = doc.documentElement;
  if (theme === "system") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", theme);
  root.dataset["themePreference"] = theme;
  setThemeColor(doc, resolved);
  return resolved;
}

export function applyReducedMotion(reduced: boolean, doc: Document = document): void {
  doc.documentElement.setAttribute("data-reduced-motion", String(reduced));
}

/** Śledzi zmianę motywu systemu, gdy wybrano `system`; zwraca funkcję odłączającą. */
export function watchSystemTheme(
  getPreference: () => ThemePreference,
  doc: Document = document,
): () => void {
  if (typeof matchMedia !== "function") return () => undefined;
  const query = matchMedia("(prefers-color-scheme: dark)");
  const listener = (): void => {
    if (getPreference() === "system") applyTheme("system", doc);
  };
  query.addEventListener("change", listener);
  return () => {
    query.removeEventListener("change", listener);
  };
}

/** Funkcja zwraca motyw zapisany lokalnie; przy braku, błędzie dostępu albo wartości spoza zbioru zwraca `system`. */
export function readStoredTheme(
  storage: Pick<Storage, "getItem"> | null = safeStorage(),
): ThemePreference {
  try {
    const raw = storage?.getItem(PREFERENCES_KEY) ?? null;
    const theme = raw === null ? undefined : (JSON.parse(raw) as { theme?: unknown }).theme;
    return isThemePreference(theme) ? theme : "system";
  } catch {
    return "system";
  }
}

function safeStorage(): Storage | null {
  try {
    return globalThis.localStorage;
  } catch {
    return null;
  }
}

const CHANNEL_NAME = "nexus-preferences";

/** Informuje pozostałe karty o zmianie motywu; to samo połączenie ma `@nexus/preferences-client`. */
export function broadcastTheme(theme: ThemePreference): void {
  if (typeof BroadcastChannel === "undefined") return;
  const channel = new BroadcastChannel(CHANNEL_NAME);
  channel.postMessage({ theme });
  channel.close();
}

/**
 * Funkcja nasłuchuje zmiany motywu w innej karcie. Przyjmuje każdy komunikat z poprawnym polem `theme`
 * (także pełny dokument preferencji), więc nie zależy od formatu wysyłanego przez klienta preferencji.
 */
export function watchThemeBroadcast(onTheme: (theme: ThemePreference) => void): () => void {
  if (typeof BroadcastChannel === "undefined") return () => undefined;
  const channel = new BroadcastChannel(CHANNEL_NAME);
  channel.onmessage = (event: MessageEvent<unknown>) => {
    const theme = (event.data as { theme?: unknown } | null)?.theme;
    if (isThemePreference(theme)) onTheme(theme);
  };
  return () => {
    channel.close();
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
