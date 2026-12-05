// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/workspaces/workspaces_app.html.ts
// Responsibility:   Implements workspaces_app.html.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — szablon strony Workspaces.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusWorkspacesAppElement} from './workspaces_app.js';

export function getHtml(this: NexusWorkspacesAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
<main>
  <h1>${this.i18n('title')}</h1>
  <p class="intro">${this.i18n('intro')}</p>
  <form @submit="${this.onSaveSubmit_}">
    <input name="title" placeholder="${this.i18n('nameLabel')}" aria-label="${this.i18n('nameLabel')}"
        maxlength="100">
    <button type="submit">${this.i18n('save')}</button>
  </form>
  ${this.error_ ? html`<p class="error" role="alert">${this.error_}</p>` : ''}
  ${this.workspaces_.length === 0 ? html`
    <p class="empty">${this.i18n('empty')}</p>` : ''}
  <ul class="workspaces">
    ${this.workspaces_.map(item => html`
      <li class="workspace" data-color="${item.color}">
        <div class="summary">
          <h2>${item.title || this.i18n('untitled')}</h2>
          <span class="meta">${this.metaLabel_(item)}</span>
        </div>
        <ul class="tabs">
          ${item.tabs.map(tab => html`<li title="${tab.url}">${tab.title || tab.url}</li>`)}
        </ul>
        <div class="actions">
          <button data-id="${item.id}" @click="${this.onOpenClick_}">
            ${item.open ? this.i18n('switch') : this.i18n('open')}
          </button>
          <button class="secondary" data-id="${item.id}" @click="${this.onDeleteClick_}">
            ${this.i18n('delete')}
          </button>
        </div>
      </li>`)}
  </ul>
</main>
<!--_html_template_end_-->`;
  // clang-format on
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
