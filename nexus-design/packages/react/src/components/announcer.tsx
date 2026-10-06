import { useSyncExternalStore } from "react";

let message = "";
const listeners = new Set<() => void>();

/** Wpisuje komunikat do obszaru `aria-live`; pusty tekst go czyści. */
export function announce(text: string): void {
  if (text === message) return;
  message = text;
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/**
 * Jeden obszar `status` osadzony w interfejsie na stałe. Czytnik ekranu zna go od chwili
 * otwarcia strony, więc tekst wpisany później jest ogłaszany niezawodnie (WCAG 4.1.3).
 */
export function Announcer() {
  const text = useSyncExternalStore(
    subscribe,
    () => message,
    () => "",
  );
  return (
    <span role="status" aria-live="polite" className="nx-visually-hidden">
      {text}
    </span>
  );
}
