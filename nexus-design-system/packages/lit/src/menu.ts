import { LitElement, html } from 'lit';
import { moveIndex, stylesFor } from './shared.ts';

/** Pozycja menu. `value` trafia do zdarzenia `select` menu. */
export class NxMenuItem extends LitElement {
  static override styles = stylesFor('menu');
  static override properties = {
    value: {},
    shortcut: {},
    disabled: { type: Boolean, reflect: true },
    danger: { type: Boolean, reflect: true },
  };

  declare value: string;
  declare shortcut: string | undefined;
  declare disabled: boolean;
  declare danger: boolean;

  constructor() {
    super();
    this.value = '';
    this.disabled = false;
    this.danger = false;
  }

  get button(): HTMLButtonElement {
    return this.renderRoot.querySelector('button') as HTMLButtonElement;
  }

  override render() {
    return html`<button
      class="nx-menu__item nx-control"
      type="button"
      role="menuitem"
      tabindex="-1"
      aria-disabled=${this.disabled ? 'true' : 'false'}
      ?data-danger=${this.danger}
    >
      <slot></slot
      >${this.shortcut ? html`<span class="nx-menu__shortcut">${this.shortcut}</span>` : ''}
    </button>`;
  }
}

/**
 * Menu kontekstowe (wzorzec ARIA „menu”): popover w top layer, pozycjonowany przy kotwicy lub w punkcie kliknięcia.
 * Klawiatura: strzałki, Home, End, Enter/Spacja (wybór), Escape i Tab (zamknięcie).
 */
export class NxMenu extends LitElement {
  static override styles = stylesFor('menu');
  static override properties = { label: {} };

  declare label: string;
  #returnFocus: HTMLElement | null = null;

  constructor() {
    super();
    this.label = '';
  }

  get surface(): HTMLElement {
    return this.renderRoot.querySelector('.nx-menu') as HTMLElement;
  }

  get items(): NxMenuItem[] {
    return [...this.querySelectorAll('nx-menu-item')] as NxMenuItem[];
  }

  get isOpen(): boolean {
    return this.surface.matches(':popover-open');
  }

  /** Otwiera menu pod elementem `anchor` albo w punkcie `{x, y}` (menu kontekstowe prawego przycisku). */
  async openAt(anchor: HTMLElement | { x: number; y: number }): Promise<void> {
    await this.updateComplete;
    const point =
      anchor instanceof HTMLElement
        ? { x: anchor.getBoundingClientRect().left, y: anchor.getBoundingClientRect().bottom + 4 }
        : anchor;
    this.#returnFocus =
      anchor instanceof HTMLElement ? anchor : (document.activeElement as HTMLElement | null);
    this.surface.style.left = `${point.x}px`;
    this.surface.style.top = `${point.y}px`;
    this.surface.showPopover();
    this.#focusItem(this.#enabledItems()[0]);
  }

  close(): void {
    if (this.isOpen) this.surface.hidePopover();
    this.#returnFocus?.focus();
    this.#returnFocus = null;
  }

  #enabledItems(): NxMenuItem[] {
    return this.items.filter((item) => !item.disabled);
  }

  #focusItem(item: NxMenuItem | undefined): void {
    item?.button.focus();
  }

  #activeItem(): NxMenuItem | undefined {
    // Fokus w shadow DOM pozycji sprawia, że jej host pasuje do :focus-within.
    return this.items.find((item) => item.matches(':focus-within'));
  }

  #select(item: NxMenuItem): void {
    if (item.disabled) return;
    this.dispatchEvent(
      new CustomEvent('select', { detail: { value: item.value }, bubbles: true, composed: true }),
    );
    this.close();
  }

  #onKeyDown(event: KeyboardEvent): void {
    const items = this.#enabledItems();
    const active = this.#activeItem();
    if (event.key === 'Escape' || event.key === 'Tab') {
      event.preventDefault();
      this.close();
      return;
    }
    if ((event.key === 'Enter' || event.key === ' ') && active) {
      event.preventDefault();
      this.#select(active);
      return;
    }
    const index = moveIndex(active ? items.indexOf(active) : -1, event.key, items.length);
    if (index !== undefined) {
      event.preventDefault();
      this.#focusItem(items[index]);
    }
  }

  #onClick(event: Event): void {
    const item = event
      .composedPath()
      .find((node): node is NxMenuItem => node instanceof NxMenuItem);
    if (item) this.#select(item);
  }

  override render() {
    return html`<div
      class="nx-menu nx-control"
      popover="auto"
      role="menu"
      aria-label=${this.label}
      style="position: fixed; inset: auto;"
      @keydown=${this.#onKeyDown}
      @click=${this.#onClick}
    >
      <slot></slot>
    </div>`;
  }
}
