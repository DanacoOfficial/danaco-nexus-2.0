// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/dom.ts
// Responsibility:   Implements dom.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const COMPACT_QUERY = "(max-width: 767.98px)";

/** Punkt przełamania `md` (768 px): poniżej niego pasek przechodzi w układ wąski. */
export function isCompactViewport(): boolean {
  return typeof matchMedia === "function" && matchMedia(COMPACT_QUERY).matches;
}

export function watchCompact(onChange: (compact: boolean) => void): () => void {
  if (typeof matchMedia !== "function") return () => undefined;
  const query = matchMedia(COMPACT_QUERY);
  const listener = (event: MediaQueryListEvent): void => {
    onChange(event.matches);
  };
  query.addEventListener("change", listener);
  return () => {
    query.removeEventListener("change", listener);
  };
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

export function focusableIn(container: HTMLElement): HTMLElement[] {
  return [...container.querySelectorAll<HTMLElement>(FOCUSABLE)].filter(
    (element) => !element.hasAttribute("hidden") && element.getAttribute("aria-hidden") !== "true",
  );
}

/** Zawija Tab i Shift+Tab wewnątrz okna, żeby fokus nie uciekał pod nie. */
export function trapTab(event: KeyboardEvent, container: HTMLElement): void {
  if (event.key !== "Tab") return;
  const items = focusableIn(container);
  const first = items[0];
  const last = items[items.length - 1];
  if (first === undefined || last === undefined) return;
  const active = container.ownerDocument.activeElement;
  if (event.shiftKey && active === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && active === last) {
    event.preventDefault();
    first.focus();
  }
}

/** Zamyka okno po Esc i po kliknięciu poza `root`; zwraca funkcję odłączającą nasłuch. */
export function listenDismiss(root: HTMLElement, close: () => void): () => void {
  const doc = root.ownerDocument;
  const onKey = (event: KeyboardEvent): void => {
    if (event.key === "Escape") close();
  };
  const onPointer = (event: PointerEvent): void => {
    if (event.target instanceof Node && !root.contains(event.target)) close();
  };
  doc.addEventListener("keydown", onKey);
  doc.addEventListener("pointerdown", onPointer);
  return () => {
    doc.removeEventListener("keydown", onKey);
    doc.removeEventListener("pointerdown", onPointer);
  };
}

/** Skrót wyszukiwania: ustawia fokus na polu, o ile użytkownik nie pisze w innym polu. */
export function matchesSearchShortcut(event: KeyboardEvent, shortcut: string): boolean {
  if (shortcut === "" || event.key !== shortcut || event.ctrlKey || event.metaKey || event.altKey) {
    return false;
  }
  const target = event.target;
  if (!(target instanceof HTMLElement)) return true;
  return !(target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/u.test(target.tagName));
}

/** Przenosi fokus na treść główną (odnośnik „Przejdź do treści”). */
export function focusMain(doc: Document, mainId: string): void {
  const main = doc.getElementById(mainId);
  if (main === null) return;
  if (!main.hasAttribute("tabindex")) main.setAttribute("tabindex", "-1");
  main.focus();
}

/** Nawigacja domyślna; wydzielona, żeby testy mogły ją podmienić. */
export function navigate(url: string): void {
  globalThis.location.assign(url);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
