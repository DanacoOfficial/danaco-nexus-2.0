import { html, type TemplateResult } from "lit";
import { defineElement, NxElement } from "../base/nx-element.ts";

let message = "";
const listeners = new Set<() => void>();

/** Wpisuje komunikat do obszaru `aria-live`; pusty tekst go czyści. */
export function announce(text: string): void {
  if (text === message) return;
  message = text;
  for (const listener of listeners) listener();
}

/**
 * Jeden obszar `status` osadzony w interfejsie na stałe. Czytnik ekranu zna go od chwili
 * otwarcia strony, więc tekst wpisany później jest ogłaszany niezawodnie (WCAG 4.1.3).
 */
export class NxAnnouncer extends NxElement {
  readonly #listener = (): void => {
    this.requestUpdate();
  };

  override connectedCallback(): void {
    super.connectedCallback();
    listeners.add(this.#listener);
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    listeners.delete(this.#listener);
  }

  override render(): TemplateResult {
    return html`<span role="status" aria-live="polite" class="nx-visually-hidden"
      >${message}</span
    >`;
  }
}

defineElement("nx-announcer", NxAnnouncer);
