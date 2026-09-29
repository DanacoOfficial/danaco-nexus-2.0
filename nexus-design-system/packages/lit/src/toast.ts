import { LitElement, html } from 'lit';
import { repeat } from 'lit/directives/repeat.js';
import { stylesFor } from './shared.ts';

export type ToastTone = 'neutral' | 'success' | 'warning' | 'danger' | 'info';

export interface ToastMessage {
  readonly id: number;
  readonly text: string;
  readonly tone: ToastTone;
}

/**
 * Obszar powiadomień (role="status", aria-live="polite"). Komunikaty znikają po `duration` ms;
 * komunikaty o błędach zostają do zamknięcia (WCAG 2.2.1 — użytkownik musi zdążyć przeczytać).
 */
export class NxToastRegion extends LitElement {
  static override styles = stylesFor('toast', 'button');
  static override properties = { messages: { state: true }, duration: { type: Number } };
  declare messages: ToastMessage[];
  declare duration: number;
  #nextId = 0;

  constructor() {
    super();
    this.messages = [];
    this.duration = 5000;
  }

  show(text: string, tone: ToastTone = 'neutral'): number {
    const id = ++this.#nextId;
    this.messages = [...this.messages, { id, text, tone }];
    if (tone !== 'danger') {
      setTimeout(() => this.dismiss(id), this.duration);
    }
    return id;
  }

  dismiss(id: number): void {
    this.messages = this.messages.filter((message) => message.id !== id);
  }

  override render() {
    return html`<div class="nx-toast-region nx-control" role="status" aria-live="polite">
      ${repeat(
        this.messages,
        (message) => message.id,
        (message) =>
          html`<div class="nx-toast" data-tone=${message.tone}>
            <span>${message.text}</span>
            <button
              class="nx-button"
              data-variant="ghost"
              data-size="small"
              type="button"
              @click=${() => this.dismiss(message.id)}
            >
              Zamknij
            </button>
          </div>`,
      )}
    </div>`;
  }
}
