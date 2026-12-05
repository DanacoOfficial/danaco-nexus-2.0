// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-styles/src/helpers.ts
// Responsibility:   Implements helpers.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type Shortcut = readonly string[];

/** Skleja nazwy klas, pomijając wartości puste. */
export function cx(...parts: readonly (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}

/** Czas z tokenu CSS w milisekundach; `null`, gdy tokenu nie ma albo brak przeglądarki. */
export function tokenMs(name: string): number | null {
  if (typeof document === "undefined") return null;
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const number = Number.parseFloat(value);
  if (!Number.isFinite(number)) return null;
  return value.endsWith("ms") ? number : number * 1000;
}

function isApplePlatform(): boolean {
  return typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform);
}

/** Zapis skrótu do wyświetlenia; Ctrl i Alt mają na macOS własne symbole. */
export function shortcutLabel(key: string): string {
  if (!isApplePlatform()) return key;
  if (key === "Ctrl") return "⌘";
  return key === "Alt" ? "⌥" : key;
}

const ARIA_KEY_NAMES: Readonly<Record<string, string>> = {
  "⏎": "Enter",
  Esc: "Escape",
  Ctrl: "Control",
  Spacja: "Space",
};

/** Funkcja zwraca wartość `aria-keyshortcuts`: nazwy klawiszy z WAI-ARIA połączone plusami. */
export function ariaKeyshortcuts(keys: Shortcut): string {
  return keys.map((key) => ARIA_KEY_NAMES[key] ?? key).join("+");
}

/** Funkcja zwraca wartość `aria-describedby` dla kontrolki opisanej przez pole formularza. */
export function describedBy(
  id: string,
  description?: string,
  error?: string,
  extra?: string,
): string | undefined {
  const parts = [
    description ? `${id}-description` : null,
    error ? `${id}-error` : null,
    extra ?? null,
  ];
  const joined = parts.filter(Boolean).join(" ");
  return joined || undefined;
}

const MAX_INITIALS = 2;

/** Funkcja zwraca inicjały z pierwszych liter kolejnych słów nazwy (najwyżej dwie). */
export function initialsOf(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, MAX_INITIALS)
    .map((word) => Array.from(word)[0]?.toLocaleUpperCase() ?? "")
    .join("");
}

const MS_PER_SECOND = 1000;
const SECONDS_PER_MINUTE = 60;

/** Funkcja zwraca czas w formacie mm:ss. */
export function formatClock(ms: number): string {
  const seconds = Math.max(0, Math.floor(ms / MS_PER_SECOND));
  const minutes = String(Math.floor(seconds / SECONDS_PER_MINUTE)).padStart(2, "0");
  return `${minutes}:${String(seconds % SECONDS_PER_MINUTE).padStart(2, "0")}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
