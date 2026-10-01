import { LitElement, html, nothing } from 'lit';
import { stylesFor } from './shared.ts';

/** Karta. `interactive` dodaje podniesienie przy najechaniu; akcję dostarcza treść (link lub przycisk w slocie). */
export class NxCard extends LitElement {
  static override styles = stylesFor('card');
  static override properties = {
    heading: {},
    interactive: { type: Boolean, reflect: true },
  };

  declare heading: string | undefined;
  declare interactive: boolean;

  constructor() {
    super();
    this.interactive = false;
  }

  override render() {
    return html`<section class="nx-card nx-control" ?data-interactive=${this.interactive}>
      ${this.heading ? html`<h3 class="nx-card__title">${this.heading}</h3>` : nothing}
      <div class="nx-card__body"><slot></slot></div>
    </section>`;
  }
}
