import { useSyncExternalStore } from "react";

const QUERY = "(prefers-reduced-motion: reduce)";

function subscribe(onChange: () => void): () => void {
  const media = typeof window.matchMedia === "function" ? window.matchMedia(QUERY) : null;
  media?.addEventListener("change", onChange);
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-reduced-motion"],
  });
  return () => {
    media?.removeEventListener("change", onChange);
    observer.disconnect();
  };
}

function getSnapshot(): boolean {
  const override = document.documentElement.dataset["reducedMotion"];
  if (override === "true") return true;
  if (override === "false") return false;
  return typeof window.matchMedia === "function" && window.matchMedia(QUERY).matches;
}

/**
 * Ograniczony ruch: przełącznik konta (`data-reduced-motion` na elemencie głównym) ma
 * pierwszeństwo przed ustawieniem systemu (`prefers-reduced-motion`).
 */
export function useReducedMotion(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, () => false);
}
