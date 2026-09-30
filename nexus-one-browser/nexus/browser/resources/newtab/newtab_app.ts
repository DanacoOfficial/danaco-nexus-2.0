// Nexus One — strona nowej karty: wyszukiwanie, najczęściej odwiedzane strony i skróty (BR-2, NF-2, ADR-0034).
// Pierwsze wyrenderowanie nie czeka na dane: pole wyszukiwania i skróty są w szablonie, kafelki dochodzą
// po odpowiedzi z historii.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {NewTabBrowserProxy} from './browser_proxy.js';
import type {Tile} from './nexus_newtab.mojom-webui.js';
import {getCss} from './newtab_app.css.js';
import {getHtml} from './newtab_app.html.js';

const NexusNewtabAppElementBase = I18nMixinLit(CrLitElement);

export class NexusNewtabAppElement extends NexusNewtabAppElementBase {
  static get is() {
    return 'nexus-newtab-app';
  }

  static override get styles() {
    return getCss();
  }

  override render() {
    return getHtml.bind(this)();
  }

  static override get properties() {
    return {
      tiles_: {type: Array},
      engineName_: {type: String},
      profileLabel_: {type: String},
    };
  }

  protected accessor tiles_: Tile[] = [];
  protected accessor engineName_: string = '';
  protected accessor profileLabel_: string = '';
  private readonly proxy_ = NewTabBrowserProxy.getInstance();

  override connectedCallback() {
    super.connectedCallback();
    void this.proxy_.getSearchEngineName().then((name) => {
      this.engineName_ = name;
    });
    void this.proxy_.getTiles().then((tiles) => {
      this.tiles_ = tiles;
    });
    void this.proxy_.getProfileKind().then(({kind, organization}) => {
      this.profileLabel_ = kind === 'business' ?
          this.i18n('profileBusiness', organization) :
          kind === 'family' ? this.i18n('profileFamily') : '';
    });
  }

  protected searchPlaceholder_(): string {
    return this.engineName_ ?
        this.i18n('searchPlaceholder', this.engineName_) :
        this.i18n('searchDisabled');
  }

  protected faviconUrl_(tile: Tile): string {
    return `chrome://favicon2/?size=32&scaleFactor=2x&pageUrl=${
        encodeURIComponent(tile.url)}&allowGoogleServerFallback=0`;
  }

  protected tileLabel_(tile: Tile): string {
    return tile.title || new URL(tile.url).hostname;
  }

  protected onSearchSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const input = (event.target as HTMLFormElement).elements.namedItem('q') as
        HTMLInputElement;
    const query = input.value.trim();
    if (query !== '') {
      this.proxy_.search(query);
    }
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-newtab-app': NexusNewtabAppElement;
  }
}

customElements.define(NexusNewtabAppElement.is, NexusNewtabAppElement);
