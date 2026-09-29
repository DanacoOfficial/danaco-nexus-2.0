import { LitElement, html } from 'lit';
import { keyed } from 'lit/directives/keyed.js';
import { moveIndex, stylesFor } from './shared.ts';

export interface TabDefinition {
  readonly id: string;
  readonly label: string;
}

/**
 * Karty (wzorzec ARIA „tabs”, aktywacja automatyczna): strzałki/Home/End przenoszą fokus i wybór,
 * aktywna karta ma tabindex 0, pozostałe -1. Treść panelu: slot o nazwie równej `id` karty.
 */
export class NxTabs extends LitElement {
  static override styles = stylesFor('tabs');
  static override properties = {
    tabs: { attribute: false },
    selected: { reflect: true },
    label: {},
  };

  declare tabs: TabDefinition[];
  declare selected: string;
  declare label: string;
  #entering = false;

  constructor() {
    super();
    this.tabs = [];
    this.selected = '';
    this.label = '';
  }

  #select(id: string, focus: boolean): void {
    if (id === this.selected) return;
    this.selected = id;
    this.#entering = true;
    this.dispatchEvent(
      new CustomEvent('change', { detail: { selected: id }, bubbles: true, composed: true }),
    );
    if (focus) {
      void this.updateComplete.then(() => {
        (this.renderRoot.querySelector(`#tab-${id}`) as HTMLElement).focus();
      });
    }
  }

  #onKeyDown(event: KeyboardEvent): void {
    const current = this.tabs.findIndex((tab) => tab.id === this.#selectedId());
    const index = moveIndex(current, event.key, this.tabs.length);
    const target = index === undefined ? undefined : this.tabs[index];
    if (target) {
      event.preventDefault();
      this.#select(target.id, true);
    }
  }

  #selectedId(): string {
    return this.tabs.some((tab) => tab.id === this.selected)
      ? this.selected
      : (this.tabs[0]?.id ?? '');
  }

  /** Panel jest tworzony od nowa przy zmianie karty (keyed), więc animacja wejścia startuje dla każdego wyboru. */
  override updated(): void {
    this.#entering = false;
  }

  override render() {
    const selected = this.#selectedId();
    return html`<div class="nx-tabs nx-control">
      <div
        class="nx-tabs__list"
        role="tablist"
        aria-label=${this.label}
        @keydown=${this.#onKeyDown}
      >
        ${this.tabs.map(
          (tab) =>
            html`<button
              id="tab-${tab.id}"
              class="nx-tabs__tab"
              type="button"
              role="tab"
              aria-selected=${tab.id === selected ? 'true' : 'false'}
              aria-controls="panel-${tab.id}"
              tabindex=${tab.id === selected ? 0 : -1}
              @click=${() => this.#select(tab.id, false)}
            >
              ${tab.label}
            </button>`,
        )}
      </div>
      ${keyed(
        selected,
        html`<div
          id="panel-${selected}"
          class="nx-tabs__panel"
          role="tabpanel"
          aria-labelledby="tab-${selected}"
          tabindex="0"
          ?data-entering=${this.#entering}
        >
          <slot name=${selected}></slot>
        </div>`,
      )}
    </div>`;
  }
}
