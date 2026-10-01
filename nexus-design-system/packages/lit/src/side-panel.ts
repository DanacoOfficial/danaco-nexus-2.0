import { LitElement, html } from 'lit';
import { stylesFor } from './shared.ts';

const RESIZE_STEP = 16;

/**
 * Panel boczny z regulacją szerokości (przeciąganie lub strzałki na uchwycie — role="separator").
 * Zdarzenie `resize` z nową szerokością pozwala zapisać ją w preferencjach (`nexus.sidebar.width`).
 */
export class NxSidePanel extends LitElement {
  static override styles = stylesFor('side-panel', 'button');
  static override properties = {
    heading: {},
    open: { type: Boolean, reflect: true },
    width: { type: Number, reflect: true },
    minWidth: { type: Number, attribute: 'min-width' },
    maxWidth: { type: Number, attribute: 'max-width' },
  };

  declare heading: string;
  declare open: boolean;
  declare width: number;
  declare minWidth: number;
  declare maxWidth: number;

  constructor() {
    super();
    this.heading = '';
    this.open = false;
    this.width = 360;
    this.minWidth = 280;
    this.maxWidth = 640;
  }

  #setWidth(width: number): void {
    const clamped = Math.round(Math.min(Math.max(width, this.minWidth), this.maxWidth));
    if (clamped === this.width) return;
    this.width = clamped;
    this.dispatchEvent(
      new CustomEvent('resize', { detail: { width: clamped }, bubbles: true, composed: true }),
    );
  }

  #onResizerKey(event: KeyboardEvent): void {
    // Panel jest przy prawej krawędzi: strzałka w lewo poszerza, w prawo zwęża.
    switch (event.key) {
      case 'ArrowLeft':
        this.#setWidth(this.width + RESIZE_STEP);
        break;
      case 'ArrowRight':
        this.#setWidth(this.width - RESIZE_STEP);
        break;
      case 'Home':
        this.#setWidth(this.minWidth);
        break;
      case 'End':
        this.#setWidth(this.maxWidth);
        break;
      default:
        return;
    }
    event.preventDefault();
  }

  #onPointerDown(event: PointerEvent): void {
    const handle = event.currentTarget as HTMLElement;
    handle.setPointerCapture(event.pointerId);
    const startX = event.clientX;
    const startWidth = this.width;
    const onMove = (move: PointerEvent) => this.#setWidth(startWidth + (startX - move.clientX));
    const onUp = () => {
      handle.removeEventListener('pointermove', onMove);
      handle.removeEventListener('pointerup', onUp);
    };
    handle.addEventListener('pointermove', onMove);
    handle.addEventListener('pointerup', onUp);
  }

  #close(): void {
    this.open = false;
    this.dispatchEvent(new Event('close', { bubbles: true, composed: true }));
  }

  override render() {
    return html`<aside
      class="nx-side-panel nx-control"
      ?data-open=${this.open}
      ?inert=${!this.open}
      aria-label=${this.heading}
      style="--nx-side-panel-width: ${this.width}px"
    >
      <button
        class="nx-side-panel__resizer"
        type="button"
        role="separator"
        aria-orientation="vertical"
        aria-label="Zmień szerokość panelu"
        aria-valuemin=${this.minWidth}
        aria-valuemax=${this.maxWidth}
        aria-valuenow=${this.width}
        @keydown=${this.#onResizerKey}
        @pointerdown=${this.#onPointerDown}
      ></button>
      <header class="nx-side-panel__header">
        <h2 class="nx-side-panel__title">${this.heading}</h2>
        <slot name="actions"></slot>
        <button
          class="nx-button"
          data-variant="ghost"
          data-size="small"
          data-icon-only
          type="button"
          aria-label="Zamknij panel"
          @click=${this.#close}
        >
          <svg viewBox="0 0 16 16" aria-hidden="true">
            <path
              d="M4 4l8 8M12 4l-8 8"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            />
          </svg>
        </button>
      </header>
      <div class="nx-side-panel__content"><slot></slot></div>
    </aside>`;
  }
}
