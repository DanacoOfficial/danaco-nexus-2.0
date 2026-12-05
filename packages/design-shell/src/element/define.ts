// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
/** Rejestruje element; powtórne wczytanie modułu nie rejestruje go drugi raz. */
export function define(tag: string, constructor: CustomElementConstructor): void {
  if (!customElements.get(tag)) customElements.define(tag, constructor);
}

let counter = 0;

/** Kolejny unikalny identyfikator do powiązań ARIA. */
export function nextId(prefix: string): string {
  counter += 1;
  return `${prefix}-${String(counter)}`;
}
