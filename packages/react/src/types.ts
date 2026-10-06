import type { ReactNode } from "react";

export type ControlSize = "sm" | "md" | "lg";
export type Tone = "neutral" | "accent" | "success" | "warning" | "danger" | "info" | "ai";
export type Shortcut = readonly string[];
export type IconSlot = ReactNode;

export interface BaseProps {
  className?: string | undefined;
  "data-testid"?: string | undefined;
}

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

/** Wartość `aria-keyshortcuts`: nazwy klawiszy z WAI-ARIA połączone plusami. */
export function ariaKeyshortcuts(keys: Shortcut): string {
  return keys.map((key) => ARIA_KEY_NAMES[key] ?? key).join("+");
}
