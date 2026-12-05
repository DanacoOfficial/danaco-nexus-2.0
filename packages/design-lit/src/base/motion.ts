// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/motion.ts
// Responsibility:   Implements motion.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const QUERY = "(prefers-reduced-motion: reduce)";

/**
 * Ograniczony ruch: przełącznik konta (`data-reduced-motion` na elemencie głównym) ma
 * pierwszeństwo przed ustawieniem systemu (`prefers-reduced-motion`).
 */
export function isReducedMotion(): boolean {
  const override = document.documentElement.dataset["reducedMotion"];
  if (override === "true") return true;
  if (override === "false") return false;
  return typeof window.matchMedia === "function" && window.matchMedia(QUERY).matches;
}

/** Wywołuje `onChange` przy zmianie ograniczenia ruchu; zwraca funkcję zdejmującą nasłuch. */
export function observeReducedMotion(onChange: (reduced: boolean) => void): () => void {
  const notify = (): void => {
    onChange(isReducedMotion());
  };
  const media = typeof window.matchMedia === "function" ? window.matchMedia(QUERY) : null;
  media?.addEventListener("change", notify);
  const observer = new MutationObserver(notify);
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-reduced-motion"],
  });
  return () => {
    media?.removeEventListener("change", notify);
    observer.disconnect();
  };
}
const MAX_STAGGER_STEPS = 4;

/** Funkcja zwraca opóźnienie wejścia elementu o danym numerze: najwyżej cztery kroki `--nx-stagger-step`. */
export function staggerDelayValue(index: number): string {
  return `calc(var(--nx-stagger-step) * ${String(Math.min(index, MAX_STAGGER_STEPS))})`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
