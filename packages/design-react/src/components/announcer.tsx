// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/announcer.tsx
// Responsibility:   Implements announcer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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
 * Komponent jest jednym obszarem `status` osadzonym w interfejsie na stałe. Czytnik ekranu zna go od chwili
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
