// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/newtab/newtab_app.ts
// Responsibility:   Implements newtab_app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — strona nowej karty (BR-2, NF-2, ADR-0034, projekt okna ADR-0047). Pierwsze wyrenderowanie nie
// czeka na dane: znak, pole i tryby są w szablonie, kafelki i karta workspace'u dochodzą po odpowiedzi
// przeglądarki. Pogoda z Open-Meteo dopiero po wyborze miasta (ADR-0048); elementy bez źródła danych
// (kalendarz, Cloud) nie są wyświetlane.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {NewTabBrowserProxy} from './browser_proxy.js';
import type {City, Tile, Weather, Workspace} from './nexus_newtab.mojom-webui.js';
import {getCss} from './newtab_app.css.js';
import {getHtml} from './newtab_app.html.js';
import {CITY_KEY, GROUP_COLORS, HIDDEN_KEY, MAX_TILES, MODE_KEY, DANACO_NEXUS_2_SHORTCUT, SHORTCUTS_KEY, readHidden, readJson, siteName, weatherKind} from './newtab_model.js';
import type {Mode, Section, Shortcut, Starter, WeatherKind} from './newtab_model.js';
import {getCustomizeCss} from './newtab_customize.css.js';

const NexusNewtabAppElementBase = I18nMixinLit(CrLitElement);

export class NexusNewtabAppElement extends NexusNewtabAppElementBase {
  static get is() {
    return 'nexus-newtab-app';
  }

  static override get styles() {
    return [getCss(), getCustomizeCss()];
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
      showWeather_: {type: Boolean},
      city_: {type: Object},
      weather_: {type: Object},
      cityResults_: {type: Array},
      citySearched_: {type: Boolean},
      customShortcuts_: {type: Array},
      addingShortcut_: {type: Boolean},
      shortcutError_: {type: String},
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
  protected accessor showWeather_: boolean = !readHidden().has('weather');
  protected accessor city_: City|null = readJson<City|null>(CITY_KEY, null);
  protected accessor weather_: Weather|null = null;
  protected accessor cityResults_: City[] = [];
  protected accessor citySearched_: boolean = false;
  protected accessor customShortcuts_: Shortcut[] = readJson<Shortcut[]>(SHORTCUTS_KEY, []);
  protected accessor addingShortcut_: boolean = false;
  protected accessor shortcutError_: string = '';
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
    this.refreshWeather_();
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

  // Metoda odświeża zegar na początku każdej minuty, w języku i strefie czasowej systemu.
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

  // Metoda zwraca skróty: wbudowany Nexus, własne skróty użytkownika, potem najczęściej odwiedzane (bez powtórzeń
  // hostów).
  protected shortcuts_(): Shortcut[] {
    const list: Shortcut[] = [DANACO_NEXUS_2_SHORTCUT, ...this.customShortcuts_];
    const hosts = new Set(list.map(shortcut => new URL(shortcut.url).host));
    for (const tile of this.tiles_) {
      const host = new URL(tile.url).host;
      if (!hosts.has(host)) {
        hosts.add(host);
        list.push({title: siteName(tile.title, host), url: tile.url});
      }
    }
    return list.slice(0, MAX_TILES);
  }

  protected iconUrl_(shortcut: Shortcut): string {
    return shortcut.icon ??
        `chrome://favicon2/?size=24&scaleFactor=2x&pageUrl=${
               encodeURIComponent(shortcut.url)}&allowGoogleServerFallback=0`;
  }

  protected removeLabel_(shortcut: Shortcut): string {
    return this.i18n('shortcutRemove', shortcut.title);
  }

  private refreshWeather_() {
    this.weather_ = null;
    if (!this.showWeather_ || !this.city_) {
      return;
    }
    void this.proxy_.getWeather(this.city_.latitude, this.city_.longitude)
        .then((weather) => {
          this.weather_ = weather;
        });
  }

  protected weatherText_(): string {
    if (!this.weather_) {
      return '';
    }
    if (this.weather_.rainFrom) {
      return this.i18n('weatherRainFrom', this.weather_.rainFrom);
    }
    const kind = weatherKind(this.weather_.code);
    return this.i18n(`weather${kind[0]!.toUpperCase()}${kind.slice(1)}`);
  }

  // Kategoria kodu WMO dla ikony plakietki (szablon rysuje słońce, chmurę, opad, śnieg, błyskawicę).
  protected weatherKind_(): WeatherKind {
    return weatherKind(this.weather_?.code ?? 0);
  }

  // Metoda zwraca widoczność elementu ikony pogody (atrybut SVG `visibility`).
  protected weatherShows_(part: 'sun'|'cloud'|'rain'|'snow'|'storm'): string {
    const kind = this.weatherKind_();
    let shown: boolean;
    if (part === 'sun') {
      shown = kind === 'clear' || kind === 'partly';
    } else if (part === 'cloud') {
      shown = kind !== 'clear';
    } else if (part === 'rain') {
      shown = kind === 'rain' || kind === 'drizzle';
    } else {
      shown = kind === part;
    }
    return shown ? 'visible' : 'hidden';
  }

  protected cityLabel_(city: City): string {
    return [city.name, city.region, city.country].filter(part => part !== '').join(', ');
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

  protected async onSetWeatherClick_() {
    this.customizeOpen_ = true;
    await this.updateComplete;
    this.shadowRoot?.querySelector<HTMLInputElement>('input[name=city]')?.focus();
  }

  protected async onCitySubmit_(event: SubmitEvent) {
    event.preventDefault();
    const input = (event.target as HTMLFormElement).elements.namedItem('city') as HTMLInputElement;
    this.cityResults_ = await this.proxy_.searchCities(input.value);
    this.citySearched_ = true;
  }

  protected onCityClick_(event: Event) {
    const index = Number((event.currentTarget as HTMLElement).dataset['index']);
    const city = this.cityResults_[index];
    if (!city) {
      return;
    }
    this.city_ = city;
    window.localStorage.setItem(CITY_KEY, JSON.stringify(city));
    this.cityResults_ = [];
    this.citySearched_ = false;
    this.refreshWeather_();
  }

  protected onAddShortcutClick_() {
    this.addingShortcut_ = true;
    this.shortcutError_ = '';
  }

  protected onShortcutCancelClick_() {
    this.addingShortcut_ = false;
  }

  protected onShortcutSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const title = (form.elements.namedItem('title') as HTMLInputElement).value.trim();
    const address = (form.elements.namedItem('url') as HTMLInputElement).value.trim();
    let url: URL;
    try {
      url = new URL(address);
    } catch {
      this.shortcutError_ = this.i18n('shortcutInvalid');
      return;
    }
    if (url.protocol !== 'https:' && url.protocol !== 'http:') {
      this.shortcutError_ = this.i18n('shortcutInvalid');
      return;
    }
    this.customShortcuts_ =
        [...this.customShortcuts_, {title: title || url.host, url: url.href, custom: true}];
    window.localStorage.setItem(SHORTCUTS_KEY, JSON.stringify(this.customShortcuts_));
    this.addingShortcut_ = false;
  }

  protected onShortcutRemoveClick_(event: Event) {
    const url = (event.currentTarget as HTMLElement).dataset['url'];
    this.customShortcuts_ = this.customShortcuts_.filter(shortcut => shortcut.url !== url);
    window.localStorage.setItem(SHORTCUTS_KEY, JSON.stringify(this.customShortcuts_));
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
    if (section === 'weather') {
      this.showWeather_ = visible;
      this.refreshWeather_();
    }
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-newtab-app': NexusNewtabAppElement;
  }
}

customElements.define(NexusNewtabAppElement.is, NexusNewtabAppElement);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
