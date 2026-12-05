// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/newtab/newtab_app.html.ts
// Responsibility:   Implements newtab_app.html.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — szablon strony nowej karty (ADR-0047; znak i napis są w nexus_newtab.html): godzina i data,
// pole z trybami „Zapytaj Nexus” i „Szukaj w sieci”, podpowiedzi pytań, skróty z ikonami stron, karta
// ostatniego workspace'u, „Dostosuj”.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusNewtabAppElement} from './newtab_app.js';

export function getHtml(this: NexusNewtabAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
<div class="top">
  ${this.showClock_ ? html`
    <div class="when"><time>${this.time_}</time><span>${this.date_}</span></div>` : html`<span></span>`}
  <div class="top-end">
    ${this.profileLabel_ ? html`
      <p class="profile-kind" role="status">${this.profileLabel_}</p>` : ''}
    ${this.showWeather_ && this.city_ && this.weather_ ? html`
      <p class="weather" title="${this.i18n('weatherAttribution')}">
        <svg viewBox="0 0 48 48" width="22" height="22" aria-hidden="true">
          <circle cx="${this.weatherKind_() === 'clear' ? 24 : 20}"
              cy="${this.weatherKind_() === 'clear' ? 24 : 18}" r="9" fill="#ffc23d"
              visibility="${this.weatherShows_('sun')}"></circle>
          <path d="M14 36h22a8 8 0 0 0 0-16 11 11 0 0 0-21 3 6.5 6.5 0 0 0-1 13z" fill="#9fb7d9"
              visibility="${this.weatherShows_('cloud')}"></path>
          <path d="M18 40l-2 4M26 40l-2 4M34 40l-2 4" stroke="#1761ff" stroke-width="2.5"
              stroke-linecap="round" visibility="${this.weatherShows_('rain')}"></path>
          <path d="M18 42h.01M26 42h.01M34 42h.01" stroke="#9fb7d9" stroke-width="4"
              stroke-linecap="round" visibility="${this.weatherShows_('snow')}"></path>
          <path d="M25 37l-4 7h5l-3 4" fill="none" stroke="#f9ab00" stroke-width="2.5"
              stroke-linejoin="round" visibility="${this.weatherShows_('storm')}"></path>
        </svg>
        <b>${this.weather_.temperature}°</b>
        <span>${this.city_.name} · ${this.weatherText_()}</span></p>` : ''}
    ${this.showWeather_ && !this.city_ ? html`
      <button type="button" class="weather" @click="${this.onSetWeatherClick_}">
        ${this.i18n('weatherSet')}</button>` : ''}
  </div>
</div>
<main>
  <div class="ask">
    <div class="modes" role="group" aria-label="${this.i18n('modes')}">
      <button type="button" class="mode-ask" aria-pressed="${this.mode_ === 'ask'}"
          @click="${this.onAskModeClick_}"><svg viewBox="0 0 24 24" aria-hidden="true"><path
    d="M12 3l1.8 4.7 4.7 1.8-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8zM19 15l.8 2.2 2.2.8-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></svg>${this.i18n('modeAsk')}</button>
      <button type="button" class="mode-web" aria-pressed="${this.mode_ === 'web'}"
          ?disabled="${this.engineName_ === ''}"
          @click="${this.onWebModeClick_}"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path
    d="m20 20-3.5-3.5"/></svg>${this.i18n('modeWeb')}</button>
    </div>
    <form role="search" @submit="${this.onSubmit_}">
      <input name="q" type="search" autocomplete="off" autofocus
          placeholder="${this.placeholder_()}" aria-label="${this.placeholder_()}">
      <button class="send" type="submit" aria-label="${this.i18n('submit')}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></button>
    </form>
    ${this.mode_ === 'ask' ? html`
      <div class="starters" role="group" aria-label="${this.i18n('starters')}">
        ${this.starters_.map(starter => html`
          <button type="button" data-prompt="${starter.prompt}" @click="${this.onStarterClick_}">
            ${starter.label}</button>`)}
      </div>` : ''}
  </div>
  ${this.showTiles_ ? html`
    <nav class="tiles" aria-label="${this.i18n('mostVisited')}">
      ${this.shortcuts_().map(shortcut => html`
        <div class="tile-wrap">
          <a class="tile" href="${shortcut.url}" title="${shortcut.url}">
            <span class="icon"><img src="${this.iconUrl_(shortcut)}" alt="" width="24" height="24"></span>
            <span class="label">${shortcut.title}</span>
          </a>
          ${shortcut.custom ? html`
            <button type="button" class="remove" data-url="${shortcut.url}"
                aria-label="${this.removeLabel_(shortcut)}"
                @click="${this.onShortcutRemoveClick_}">×</button>` : ''}
        </div>`)}
      <button type="button" class="tile add" @click="${this.onAddShortcutClick_}">
        <span class="icon" aria-hidden="true">+</span>
        <span class="label">${this.i18n('addShortcut')}</span>
      </button>
    </nav>
    ${this.addingShortcut_ ? html`
      <form class="add-form" @submit="${this.onShortcutSubmit_}">
        <label>${this.i18n('shortcutName')} <input name="title" autocomplete="off"></label>
        <label>${this.i18n('shortcutUrl')}
          <input name="url" type="url" required autocomplete="off" placeholder="https://"></label>
        <button type="submit">${this.i18n('shortcutSave')}</button>
        <button type="button" @click="${this.onShortcutCancelClick_}">${this.i18n('shortcutCancel')}</button>
        ${this.shortcutError_ ? html`<p class="error" role="alert">${this.shortcutError_}</p>` : ''}
      </form>` : ''}` : ''}
  ${this.showCards_ && this.workspace_ ? html`
    <section class="cards" aria-label="${this.i18n('cards')}">
      <button type="button" class="card workspace" @click="${this.onWorkspaceClick_}">
        <span class="kind"><span class="dot" style="background:${this.workspaceColor_()}"></span>
          ${this.i18n('workspaceCard')}</span>
        <span class="title">${this.workspace_.title || this.i18n('workspaceUntitled')} ·
          ${this.workspace_.tabCountLabel}</span>
        <span class="detail">${this.workspace_.tabTitles.join(', ')}</span>
      </button>
    </section>` : ''}
</main>
<div class="customize">
  <button type="button" aria-expanded="${this.customizeOpen_}" @click="${this.onCustomizeClick_}">
    ${this.i18n('customize')}</button>
  ${this.customizeOpen_ ? html`
    <fieldset>
      <legend>${this.i18n('customize')}</legend>
      <label><input type="checkbox" .checked="${this.showClock_}"
          data-section="clock" @change="${this.onSectionChange_}"> ${this.i18n('showClock')}</label>
      <label><input type="checkbox" .checked="${this.showWeather_}"
          data-section="weather" @change="${this.onSectionChange_}"> ${this.i18n('showWeather')}</label>
      <label><input type="checkbox" .checked="${this.showTiles_}"
          data-section="tiles" @change="${this.onSectionChange_}"> ${this.i18n('showTiles')}</label>
      <label><input type="checkbox" .checked="${this.showCards_}"
          data-section="cards" @change="${this.onSectionChange_}"> ${this.i18n('showCards')}</label>
      ${this.showWeather_ ? html`
        <form class="city" @submit="${this.onCitySubmit_}">
          <label>${this.i18n('weatherCity')}
            <input name="city" type="search" autocomplete="off"
                placeholder="${this.i18n('weatherCityPlaceholder')}"
                .value="${this.city_?.name ?? ''}"></label>
          <button type="submit">${this.i18n('weatherCitySearch')}</button>
        </form>
        ${this.cityResults_.map((city, index) => html`
          <button type="button" class="city-result" data-index="${index}"
              @click="${this.onCityClick_}">${this.cityLabel_(city)}</button>`)}
        ${this.citySearched_ && this.cityResults_.length === 0 ? html`
          <p class="hint" role="status">${this.i18n('weatherNoCities')}</p>` : ''}
        <p class="hint">${this.i18n('weatherAttribution')}</p>` : ''}
    </fieldset>` : ''}
</div>
<!--_html_template_end_-->`;
  // clang-format on
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
