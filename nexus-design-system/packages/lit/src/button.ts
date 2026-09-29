import { LitElement, html, nothing } from 'lit';
import { stylesFor } from './shared.ts';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type ButtonSize = 'small' | 'medium' | 'large';

/**
 * Przycisk. `label` jest wymagany dla przycisków z samą ikoną (trafia do aria-label).
 * `type="submit"` wysyła formularz, w którym osadzono element (form-associated custom element).
 */
export class NxButton extends LitElement {
  static override styles = stylesFor('button');
  static formAssociated = true;
  static override properties = {
    variant: { reflect: true },
    size: { reflect: true },
    type: {},
    disabled: { type: Boolean, reflect: true },
    iconOnly: { type: Boolean, attribute: 'icon-only' },
    label: {},
  };

  declare variant: ButtonVariant;
  declare size: ButtonSize;
  declare type: 'button' | 'submit' | 'reset';
  declare disabled: boolean;
  declare iconOnly: boolean;
  declare label: string | undefined;
  readonly #internals: ElementInternals;

  constructor() {
    super();
    this.variant = 'secondary';
    this.size = 'medium';
    this.type = 'button';
    this.disabled = false;
    this.iconOnly = false;
    this.#internals = this.attachInternals();
  }

  #onClick(): void {
    const form = this.#internals.form;
    if (form === null || this.disabled) return;
    if (this.type === 'submit') form.requestSubmit();
    if (this.type === 'reset') form.reset();
  }

  override render() {
    return html`<button
      class="nx-button nx-control"
      part="button"
      type="button"
      data-variant=${this.variant}
      data-size=${this.size}
      ?data-icon-only=${this.iconOnly}
      ?disabled=${this.disabled}
      aria-label=${this.label ?? nothing}
      @click=${this.#onClick}
    >
      <slot></slot>
    </button>`;
  }
}
