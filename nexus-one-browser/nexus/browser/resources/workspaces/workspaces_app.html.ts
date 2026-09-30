// Nexus One — szablon strony Workspaces.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusWorkspacesAppElement} from './workspaces_app.js';

export function getHtml(this: NexusWorkspacesAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
<main>
  <h1>Workspaces</h1>
  <p class="intro">Zapisane grupy kart odtwarzane jednym kliknięciem i synchronizowane z kontem Nexus.</p>
  <form @submit="${this.onSaveSubmit_}">
    <input name="title" placeholder="Nazwa workspace'u" aria-label="Nazwa workspace'u"
        maxlength="100">
    <button type="submit">Zapisz karty tego okna</button>
  </form>
  ${this.error_ ? html`<p class="error" role="alert">${this.error_}</p>` : ''}
  ${this.workspaces_.length === 0 ? html`
    <p class="empty">Brak zapisanych workspace'ów.</p>` : ''}
  <ul class="workspaces">
    ${this.workspaces_.map(item => html`
      <li class="workspace" data-color="${item.color}">
        <div class="summary">
          <h2>${item.title || 'Bez nazwy'}</h2>
          <span class="meta">${this.tabCountLabel_(item)}${item.open ? ' · otwarty' : ''}</span>
        </div>
        <ul class="tabs">
          ${item.tabs.map(tab => html`<li title="${tab.url}">${tab.title || tab.url}</li>`)}
        </ul>
        <div class="actions">
          <button data-id="${item.id}" @click="${this.onOpenClick_}">
            ${item.open ? 'Przejdź' : 'Otwórz'}
          </button>
          <button class="secondary" data-id="${item.id}" @click="${this.onDeleteClick_}">
            Usuń
          </button>
        </div>
      </li>`)}
  </ul>
</main>
<!--_html_template_end_-->`;
  // clang-format on
}
