import { LitElement, html, nothing } from 'lit';
import { live } from 'lit/directives/live.js';
import { stylesFor } from './shared.ts';

let nextId = 0;

/** Pole tekstowe z etykietą, podpowiedzią i komunikatem błędu powiązanymi przez aria-describedby. */
export class NxTextField extends LitElement {
  static override styles = stylesFor('text-field');
  static formAssociated = true;
  static override properties = {
    label: {},
    value: {},
    name: { reflect: true },
    type: {},
    placeholder: {},
    hint: {},
    error: {},
    autocomplete: {},
    required: { type: Boolean, reflect: true },
    disabled: { type: Boolean, reflect: true },
  };

  declare label: string;
  declare value: string;
  declare name: string | undefined;
  declare type: 'text' | 'email' | 'password' | 'search' | 'url' | 'tel' | 'number';
  declare placeholder: string | undefined;
  declare hint: string | undefined;
  declare error: string | undefined;
  declare autocomplete: string | undefined;
  declare required: boolean;
  declare disabled: boolean;
  readonly #internals: ElementInternals;
  readonly #id = `nx-field-${++nextId}`;

  constructor() {
    super();
    this.label = '';
    this.value = '';
    this.type = 'text';
    this.required = false;
    this.disabled = false;
    this.#internals = this.attachInternals();
  }

  override updated(): void {
    this.#internals.setFormValue(this.value);
    if (this.required && this.value === '') {
      this.#internals.setValidity({ valueMissing: true }, this.label);
    } else {
      this.#internals.setValidity({});
    }
  }

  #onInput(event: Event): void {
    this.value = (event.target as HTMLInputElement).value;
    this.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  }

  override render() {
    const described = [this.hint ? `${this.#id}-hint` : '', this.error ? `${this.#id}-error` : '']
      .filter((id) => id !== '')
      .join(' ');
    return html`<div class="nx-field nx-control">
      <label class="nx-field__label" for=${this.#id}>${this.label}</label>
      <input
        id=${this.#id}
        class="nx-field__input"
        .value=${live(this.value)}
        type=${this.type}
        name=${this.name ?? nothing}
        placeholder=${this.placeholder ?? nothing}
        autocomplete=${this.autocomplete ?? nothing}
        ?required=${this.required}
        ?disabled=${this.disabled}
        aria-invalid=${this.error ? 'true' : 'false'}
        aria-describedby=${described === '' ? nothing : described}
        @input=${this.#onInput}
      />
      ${this.hint ? html`<span id="${this.#id}-hint" class="nx-field__hint">${this.hint}</span>` : nothing}
      ${
        this.error
          ? html`<span id="${this.#id}-error" class="nx-field__error" role="alert"
              >${this.error}</span
            >`
          : nothing
      }
    </div>`;
  }
}
