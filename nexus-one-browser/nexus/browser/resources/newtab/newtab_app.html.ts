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
  ${this.profileLabel_ ? html`
    <p class="profile-kind" role="status">${this.profileLabel_}</p>` : ''}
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
  ${this.showTiles_ && this.tiles_.length > 0 ? html`
    <nav class="tiles" aria-label="${this.i18n('mostVisited')}">
      ${this.tiles_.map(tile => html`
        <a class="tile" href="${tile.url}" title="${tile.url}">
          <span class="icon"><img src="${this.faviconUrl_(tile)}" alt="" width="24" height="24"></span>
          <span>${this.tileLabel_(tile)}</span>
        </a>`)}
    </nav>` : ''}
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
      <label><input type="checkbox" .checked="${this.showTiles_}"
          data-section="tiles" @change="${this.onSectionChange_}"> ${this.i18n('showTiles')}</label>
      <label><input type="checkbox" .checked="${this.showCards_}"
          data-section="cards" @change="${this.onSectionChange_}"> ${this.i18n('showCards')}</label>
    </fieldset>` : ''}
</div>
<!--_html_template_end_-->`;
  // clang-format on
}
