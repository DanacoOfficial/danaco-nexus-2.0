import { LitElement, html } from 'lit';
import { stylesFor } from './shared.ts';

/**
 * Dialog modalny na natywnym <dialog>: top layer, pułapka fokusu, zamknięcie klawiszem Esc.
 * Zdarzenie `close` z `detail.returnValue` — wartość przycisku, którym zamknięto dialog.
 */
export class NxDialog extends LitElement {
  static override styles = stylesFor('dialog', 'button');
  static override properties = {
    heading: {},
    open: { type: Boolean, reflect: true },
  };

  declare heading: string;
  declare open: boolean;

  constructor() {
    super();
    this.heading = '';
    this.open = false;
  }

  get dialog(): HTMLDialogElement {
    return this.renderRoot.querySelector('dialog') as HTMLDialogElement;
  }

  show(): void {
    this.open = true;
  }

  close(returnValue = ''): void {
    if (this.dialog.open) this.dialog.close(returnValue);
  }

  override updated(changed: Map<string, unknown>): void {
    if (!changed.has('open')) return;
    if (this.open && !this.dialog.open) this.dialog.showModal();
    if (!this.open && this.dialog.open) this.dialog.close();
  }

  #onClose(): void {
    this.open = false;
    this.dispatchEvent(
      new CustomEvent('close', {
        detail: { returnValue: this.dialog.returnValue },
        bubbles: true,
        composed: true,
      }),
    );
  }

  override render() {
    return html`<dialog
      class="nx-dialog nx-control"
      aria-labelledby="title"
      @close=${this.#onClose}
    >
      <div class="nx-dialog__header">
        <h2 id="title" class="nx-dialog__title">${this.heading}</h2>
      </div>
      <div class="nx-dialog__body"><slot></slot></div>
      <div class="nx-dialog__actions"><slot name="actions"></slot></div>
    </dialog>`;
  }
}
