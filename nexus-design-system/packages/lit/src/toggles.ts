import { LitElement, html } from 'lit';
import { stylesFor } from './shared.ts';

/** Wspólna logika przełączników. Klawiatura: natywny <button> zamienia Spację i Enter na click. */
abstract class ToggleBase extends LitElement {
  static override properties = {
    checked: { type: Boolean, reflect: true },
    disabled: { type: Boolean, reflect: true },
    label: {},
  };

  declare checked: boolean;
  declare disabled: boolean;
  declare label: string;

  constructor() {
    super();
    this.checked = false;
    this.disabled = false;
    this.label = '';
  }

  protected toggle(): void {
    if (this.disabled) return;
    this.checked = !this.checked;
    this.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
  }
}

export class NxSwitch extends ToggleBase {
  static override styles = stylesFor('switch');

  override render() {
    return html`<button
      class="nx-switch nx-control"
      type="button"
      role="switch"
      aria-checked=${this.checked ? 'true' : 'false'}
      aria-disabled=${this.disabled ? 'true' : 'false'}
      @click=${this.toggle}
    >
      <span class="nx-switch__track" aria-hidden="true"
        ><span class="nx-switch__thumb"></span
      ></span>
      <span>${this.label}</span>
    </button>`;
  }
}

export class NxCheckbox extends ToggleBase {
  static override styles = stylesFor('checkbox');

  override render() {
    return html`<button
      class="nx-checkbox nx-control"
      type="button"
      role="checkbox"
      aria-checked=${this.checked ? 'true' : 'false'}
      aria-disabled=${this.disabled ? 'true' : 'false'}
      @click=${this.toggle}
    >
      <span class="nx-checkbox__box" aria-hidden="true">
        <svg class="nx-checkbox__mark" viewBox="0 0 12 12" fill="none">
          <path
            d="M2.5 6.5l2.2 2.2L9.5 3.8"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </span>
      <span>${this.label}</span>
    </button>`;
  }
}
