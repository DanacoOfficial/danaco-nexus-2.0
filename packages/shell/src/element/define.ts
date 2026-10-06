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
