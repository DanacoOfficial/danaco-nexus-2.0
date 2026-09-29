import { LitElement, html, nothing } from 'lit';
import { initials, stylesFor } from './shared.ts';

export class NxSpinner extends LitElement {
  static override styles = stylesFor('feedback');
  static override properties = { label: {} };
  declare label: string;

  constructor() {
    super();
    this.label = 'Ładowanie';
  }

  override render() {
    return html`<span class="nx-spinner nx-control" role="status" aria-label=${this.label}></span>`;
  }
}

/** Pasek postępu; bez `value` — stan nieokreślony (brak aria-valuenow). */
export class NxProgress extends LitElement {
  static override styles = stylesFor('feedback');
  static override properties = { value: { type: Number }, max: { type: Number }, label: {} };
  declare value: number | undefined;
  declare max: number;
  declare label: string;

  constructor() {
    super();
    this.max = 100;
    this.label = '';
  }

  override render() {
    const ratio = this.value === undefined ? 1 : Math.min(Math.max(this.value / this.max, 0), 1);
    return html`<div
      class="nx-progress nx-control"
      role="progressbar"
      aria-label=${this.label}
      aria-valuemin="0"
      aria-valuemax=${this.max}
      aria-valuenow=${this.value ?? nothing}
    >
      <div class="nx-progress__bar" style="transform: scaleX(${ratio})"></div>
    </div>`;
  }
}

export class NxEmptyState extends LitElement {
  static override styles = stylesFor('feedback');
  static override properties = { heading: {}, description: {} };
  declare heading: string;
  declare description: string | undefined;

  constructor() {
    super();
    this.heading = '';
  }

  override render() {
    return html`<div class="nx-empty-state nx-control">
      <slot name="icon"></slot>
      <h2 class="nx-empty-state__title">${this.heading}</h2>
      ${this.description ? html`<p class="nx-empty-state__description">${this.description}</p>` : nothing}
      <slot name="actions"></slot>
    </div>`;
  }
}

export type BadgeTone = 'accent' | 'success' | 'warning' | 'danger';

export class NxBadge extends LitElement {
  static override styles = stylesFor('feedback');
  static override properties = { tone: { reflect: true } };
  declare tone: BadgeTone;

  constructor() {
    super();
    this.tone = 'accent';
  }

  override render() {
    return html`<span class="nx-badge nx-control" data-tone=${this.tone}><slot></slot></span>`;
  }
}

/** Awatar: zdjęcie albo inicjały. Nazwa jest zawsze dostępna dla czytników ekranu. */
export class NxAvatar extends LitElement {
  static override styles = stylesFor('feedback');
  static override properties = { name: {}, src: {}, size: { reflect: true } };
  declare name: string;
  declare src: string | undefined;
  declare size: 'medium' | 'large';

  constructor() {
    super();
    this.name = '';
    this.size = 'medium';
  }

  override render() {
    return html`<span
      class="nx-avatar nx-control"
      data-size=${this.size}
      role="img"
      aria-label=${this.name}
    >
      ${this.src ? html`<img src=${this.src} alt="" />` : initials(this.name)}
    </span>`;
  }
}
