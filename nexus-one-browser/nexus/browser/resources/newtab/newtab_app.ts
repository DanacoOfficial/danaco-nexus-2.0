// Nexus One — strona nowej karty (BR-2, NF-2, ADR-0034, projekt okna ADR-0047). Pierwsze wyrenderowanie nie
// czeka na dane: znak, pole i tryby są w szablonie, kafelki i karta workspace'u dochodzą po odpowiedzi
// przeglądarki. Elementy bez źródła danych (pogoda, kalendarz, Cloud) nie są wyświetlane.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {NewTabBrowserProxy} from './browser_proxy.js';
import type {Tile, Workspace} from './nexus_newtab.mojom-webui.js';
import {getCss} from './newtab_app.css.js';
import {getHtml} from './newtab_app.html.js';

type Mode = 'ask'|'web';
type Section = 'clock'|'tiles'|'cards';

interface Starter {
  label: string;
  prompt: string;
}

// Ustawienia „Dostosuj” są wygodą tego profilu przeglądarki (localStorage strony), nie danymi konta.
const MODE_KEY = 'nexus-newtab-mode';
const HIDDEN_KEY = 'nexus-newtab-hidden';

// Barwy grup kart Chromium (tab_groups::TabGroupColorId) dla kropki karty workspace'u.
const GROUP_COLORS: Record<string, string> = {
  grey: '#5f6368',
  blue: '#1a73e8',
  red: '#d93025',
  yellow: '#f9ab00',
  green: '#188038',
  pink: '#d01884',
  purple: '#a142f4',
  cyan: '#007b83',
  orange: '#fa903e',
};

function readHidden(): Set<Section> {
  try {
    return new Set(JSON.parse(window.localStorage.getItem(HIDDEN_KEY) ?? '[]'));
  } catch {
    return new Set();
  }
}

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
      mode_: {type: String},
      time_: {type: String},
      date_: {type: String},
      workspace_: {type: Object},
      showClock_: {type: Boolean},
      showTiles_: {type: Boolean},
      showCards_: {type: Boolean},
      customizeOpen_: {type: Boolean},
    };
  }

  protected accessor tiles_: Tile[] = [];
  protected accessor engineName_: string = '';
  protected accessor profileLabel_: string = '';
  protected accessor mode_: Mode =
      window.localStorage.getItem(MODE_KEY) === 'web' ? 'web' : 'ask';
  protected accessor time_: string = '';
  protected accessor date_: string = '';
  protected accessor workspace_: Workspace|null = null;
  protected accessor showClock_: boolean = !readHidden().has('clock');
  protected accessor showTiles_: boolean = !readHidden().has('tiles');
  protected accessor showCards_: boolean = !readHidden().has('cards');
  protected accessor customizeOpen_: boolean = false;
  protected readonly starters_: Starter[] = [
    {label: this.i18n('starterSummarize'), prompt: this.i18n('starterSummarizePrompt')},
    {label: this.i18n('starterTranslate'), prompt: this.i18n('starterTranslatePrompt')},
    {label: this.i18n('starterEmail'), prompt: this.i18n('starterEmailPrompt')},
    {label: this.i18n('starterPlan'), prompt: this.i18n('starterPlanPrompt')},
  ];
  private readonly proxy_ = NewTabBrowserProxy.getInstance();
  private clockTimer_: number|null = null;

  override connectedCallback() {
    super.connectedCallback();
    this.tick_();
    void this.proxy_.getSearchEngineName().then((name) => {
      this.engineName_ = name;
      if (name === '' && this.mode_ === 'web') {
        this.mode_ = 'ask';
      }
    });
    void this.proxy_.getTiles().then((tiles) => {
      this.tiles_ = tiles;
    });
    void this.proxy_.getWorkspace().then((workspace) => {
      this.workspace_ = workspace;
    });
    void this.proxy_.getProfileKind().then(({kind, organization}) => {
      this.profileLabel_ = kind === 'business' ?
          this.i18n('profileBusiness', organization) :
          kind === 'family' ? this.i18n('profileFamily') : '';
    });
  }

  override disconnectedCallback() {
    super.disconnectedCallback();
    if (this.clockTimer_ !== null) {
      window.clearTimeout(this.clockTimer_);
      this.clockTimer_ = null;
    }
  }

  // Zegar odświeżany na początku każdej minuty, w języku i strefie czasowej systemu.
  private tick_() {
    const now = new Date();
    this.time_ = now.toLocaleTimeString(undefined, {hour: '2-digit', minute: '2-digit'});
    this.date_ = now.toLocaleDateString(undefined, {weekday: 'long', day: 'numeric', month: 'long'});
    this.clockTimer_ = window.setTimeout(
        () => this.tick_(), (60 - now.getSeconds()) * 1000 - now.getMilliseconds());
  }

  protected placeholder_(): string {
    if (this.mode_ === 'ask') {
      return this.i18n('askPlaceholder');
    }
    return this.engineName_ ? this.i18n('searchPlaceholder', this.engineName_) :
                              this.i18n('searchDisabled');
  }

  protected faviconUrl_(tile: Tile): string {
    return `chrome://favicon2/?size=24&scaleFactor=2x&pageUrl=${
        encodeURIComponent(tile.url)}&allowGoogleServerFallback=0`;
  }

  protected tileLabel_(tile: Tile): string {
    return tile.title || new URL(tile.url).hostname;
  }

  protected workspaceColor_(): string {
    return GROUP_COLORS[this.workspace_?.color ?? 'grey'] ?? GROUP_COLORS['grey']!;
  }

  private setMode_(mode: Mode) {
    this.mode_ = mode;
    window.localStorage.setItem(MODE_KEY, mode);
    this.input_()?.focus();
  }

  private input_(): HTMLInputElement|null {
    return this.shadowRoot?.querySelector<HTMLInputElement>('input[name=q]') ?? null;
  }

  protected onAskModeClick_() {
    this.setMode_('ask');
  }

  protected onWebModeClick_() {
    this.setMode_('web');
  }

  protected onStarterClick_(event: Event) {
    const input = this.input_();
    if (input) {
      input.value = (event.currentTarget as HTMLElement).dataset['prompt'] ?? '';
      input.focus();
    }
  }

  protected onSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const input = this.input_();
    const query = input?.value.trim() ?? '';
    if (query === '') {
      return;
    }
    if (this.mode_ === 'ask') {
      this.proxy_.askAssistant(query);
      input!.value = '';
      return;
    }
    this.proxy_.search(query);
  }

  protected onWorkspaceClick_() {
    if (this.workspace_) {
      this.proxy_.openWorkspace(this.workspace_.id);
    }
  }

  protected onCustomizeClick_() {
    this.customizeOpen_ = !this.customizeOpen_;
  }

  protected onSectionChange_(event: Event) {
    const checkbox = event.target as HTMLInputElement;
    const section = checkbox.dataset['section'] as Section;
    const visible = checkbox.checked;
    const hidden = readHidden();
    if (visible) {
      hidden.delete(section);
    } else {
      hidden.add(section);
    }
    window.localStorage.setItem(HIDDEN_KEY, JSON.stringify([...hidden]));
    this.showClock_ = !hidden.has('clock');
    this.showTiles_ = !hidden.has('tiles');
    this.showCards_ = !hidden.has('cards');
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-newtab-app': NexusNewtabAppElement;
  }
}

customElements.define(NexusNewtabAppElement.is, NexusNewtabAppElement);
