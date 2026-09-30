// Nexus One — szablon strony nowej karty.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusNewtabAppElement} from './newtab_app.js';

export function getHtml(this: NexusNewtabAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
<main>
  <h1 class="brand"><span class="mark" aria-hidden="true"></span>Nexus One</h1>
  ${this.profileLabel_ ? html`
    <p class="profile-kind" role="status">${this.profileLabel_}</p>` : ''}
  <form class="search" role="search" @submit="${this.onSearchSubmit_}">
    <input name="q" type="search" autocomplete="off" autofocus
        ?disabled="${this.engineName_ === ''}"
        placeholder="${this.searchPlaceholder_()}"
        aria-label="${this.searchPlaceholder_()}">
  </form>
  <nav class="tiles" aria-label="${this.i18n('mostVisited')}">
    ${this.tiles_.map(tile => html`
      <a class="tile" href="${tile.url}" title="${tile.url}">
        <img src="${this.faviconUrl_(tile)}" alt="" width="32" height="32">
        <span>${this.tileLabel_(tile)}</span>
      </a>`)}
  </nav>
  <nav class="shortcuts" aria-label="${this.i18n('shortcuts')}">
    <a href="chrome://nexus-workspaces/">${this.i18n('workspaces')}</a>
    <a href="chrome://history/">${this.i18n('history')}</a>
    <a href="chrome://bookmarks/">${this.i18n('bookmarks')}</a>
    <a href="chrome://downloads/">${this.i18n('downloads')}</a>
    <a href="chrome://settings/">${this.i18n('settings')}</a>
  </nav>
</main>
<!--_html_template_end_-->`;
  // clang-format on
}
