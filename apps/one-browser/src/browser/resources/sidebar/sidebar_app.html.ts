// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/sidebar/sidebar_app.html.ts
// Responsibility:   Implements sidebar_app.html.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — szablon panelu Nexus.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusSidebarAppElement} from './sidebar_app.js';

export function getHtml(this: NexusSidebarAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
<nav role="tablist" aria-label="${this.i18n('sections')}">
  ${this.sections_.map(section => html`
    <button role="tab" data-section="${section}" aria-selected="${this.section_ === section}"
        @click="${this.onSectionClick_}">${this.i18n(section)}</button>`)}
</nav>
${this.error_ ? html`<p class="error" role="alert">${this.error_}</p>` : ''}
${this.status_ ? html`<p class="status" role="status">${this.status_}</p>` : ''}
${this.needsAccount_ ? html`
  <section class="signin">
    <p>${this.i18n('signinIntro')}</p>
    <button class="primary" @click="${this.onSignInClick_}">${this.i18n('signin')}</button>
  </section>` : ''}

${this.section_ === 'history' ? html`
  <section role="tabpanel" aria-label="${this.i18n('history')}">
    <input type="search" name="history-query" aria-label="${this.i18n('searchHistory')}"
        placeholder="${this.i18n('searchHistory')}" .value="${this.historyQuery_}"
        @input="${this.onHistorySearchInput_}">
    ${this.history_.length === 0 && !this.busy_ ? html`
      <p class="empty">${this.i18n('historyEmpty')}</p>` : ''}
    <ul class="list history">
      ${this.history_.map((entry, index) => html`
        <li><button class="row" data-index="${index}" @click="${this.onHistoryClick_}">
          <span class="glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"></circle><path d="M12 8v4l3 2"></path></svg></span>
          <span class="title">${entry.title || entry.url}</span>
          <span class="meta">${this.formatTime_(entry.visitTime)}</span>
        </button></li>`)}
    </ul>
  </section>` : ''}

${this.section_ === 'cloud' && !this.needsAccount_ ? html`
  <section role="tabpanel" aria-label="${this.i18n('cloud')}">
    <header class="crumbs">
      <button class="secondary" ?disabled="${this.folders_.length < 2}"
          aria-label="${this.i18n('folderUp')}" title="${this.i18n('folderUp')}"
          @click="${this.onFolderUpClick_}">↑</button>
      <span class="path">${this.folders_.map(folder => folder.name).join(' / ')}</span>
    </header>
    ${this.nodes_.length === 0 && !this.busy_ ? html`
      <p class="empty">${this.i18n('folderEmpty')}</p>` : ''}
    <ul class="list cloud">
      ${this.nodes_.map((node, index) => html`
        <li><button class="row" data-index="${index}" @click="${this.onNodeClick_}"
            aria-label="${node.isFolder ? node.name : `${this.i18n('download')}: ${node.name}`}">
          ${node.isFolder ? html`<span class="glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path></svg></span>` : html`<span class="glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"></path><path d="M14 3v5h5"></path></svg></span>`}
          <span class="title">${node.name}</span>
          ${node.isFolder ? '' : html`<span class="meta">${this.formatSize_(node.size)}</span>`}
        </button></li>`)}
    </ul>
    <h2>${this.i18n('downloads')}</h2>
    ${this.downloads_.length === 0 ? html`
      <p class="empty">${this.i18n('downloadsEmpty')}</p>` : ''}
    <ul class="list downloads">
      ${this.downloads_.map((item, index) => html`
        <li class="inline">
          <span class="title">${item.name}</span>
          <button class="secondary save-download" data-index="${index}" ?disabled="${this.busy_}"
              aria-label="${this.i18n('saveToCloud')}: ${item.name}"
              @click="${this.onSaveDownloadClick_}">${this.i18n('saveToCloud')}</button>
        </li>`)}
    </ul>
    <h2>${this.i18n('backup')}</h2>
    <p class="meta">${this.i18n('backupIntro')}</p>
    <div class="inline">
      <input type="password" name="backup-passphrase" autocomplete="off"
          aria-label="${this.i18n('passphrase')}" placeholder="${this.i18n('passphrase')}"
          .value="${this.passphrase_}" @input="${this.onPassphraseInput_}">
      <button class="primary create-backup" ?disabled="${this.busy_}"
          @click="${this.onCreateBackupClick_}">${this.i18n('createBackup')}</button>
    </div>
    ${this.backups_.length === 0 ? html`
      <p class="empty">${this.i18n('backupsEmpty')}</p>` : ''}
    <ul class="list backups">
      ${this.backups_.map((backup, index) => html`
        <li class="inline">
          <span class="title">${backup.deviceName} — ${backup.profileName}
            <span class="meta">${backup.createdAt}</span></span>
          <button class="secondary restore-backup" data-index="${index}" ?disabled="${this.busy_}"
              @click="${this.onRestoreBackupClick_}">${this.i18n('restore')}</button>
        </li>`)}
    </ul>
    ${this.restoreSummary_ ? html`
      <div class="restore-summary" role="status">
        <p>${this.i18n('restored', this.restoreSummary_.settingsRestored)}</p>
        ${this.restoreSummary_.extensions.length > 0 ? html`
          <h3>${this.i18n('backupExtensions')}</h3>
          <ul class="list">
            ${this.restoreSummary_.extensions.map(extension => html`
              <li class="inline">
                <span class="title">${extension.name} ${extension.version}</span>
                <button class="secondary" data-id="${extension.id}"
                    @click="${this.onInstallExtensionClick_}">${this.i18n('install')}</button>
              </li>`)}
          </ul>` : ''}
      </div>` : ''}
  </section>` : ''}

${this.section_ === 'notes' && !this.needsAccount_ ? html`
  <section role="tabpanel" aria-label="${this.i18n('notes')}">
    <header>
      <button class="secondary" @click="${this.onNewNoteClick_}">${this.i18n('newNote')}</button>
    </header>
    <form class="note" @submit="${this.onNoteSubmit_}">
      <input name="note-title" aria-label="${this.i18n('noteTitle')}"
          placeholder="${this.i18n('noteTitle')}" .value="${this.noteTitle_}"
          @input="${this.onNoteTitleInput_}">
      <textarea name="note-text" rows="8" aria-label="${this.i18n('noteText')}"
          .value="${this.noteText_}" @input="${this.onNoteTextInput_}"></textarea>
      <button class="primary" type="submit" ?disabled="${this.busy_}">${this.i18n('save')}</button>
    </form>
    ${this.notes_.length === 0 && !this.busy_ ? html`
      <p class="empty">${this.i18n('notesEmpty')}</p>` : ''}
    <ul class="list notes">
      ${this.notes_.map((note, index) => html`
        <li><button class="row" data-index="${index}" aria-current="${note.id === this.noteId_}"
            @click="${this.onNoteClick_}">
          <span class="glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 6h14M5 12h10M5 18h7"></path></svg></span>
          <span class="title">${note.name}</span>
        </button></li>`)}
    </ul>
  </section>` : ''}

${this.section_ === 'collections' && !this.needsAccount_ ? html`
  <section role="tabpanel" aria-label="${this.i18n('collections')}">
    <form class="inline" @submit="${this.onCollectionSubmit_}">
      <input name="collection-title" aria-label="${this.i18n('collectionTitle')}"
          placeholder="${this.i18n('newCollection')}" .value="${this.newCollectionTitle_}"
          @input="${this.onNewCollectionInput_}">
      <button class="primary" type="submit" ?disabled="${this.busy_}">${this.i18n('create')}</button>
    </form>
    ${this.collections_.length === 0 && !this.busy_ ? html`
      <p class="empty">${this.i18n('collectionsEmpty')}</p>` : html`
      <div class="inline">
        <select name="collection" aria-label="${this.i18n('collections')}"
            .value="${this.collectionId_}" @change="${this.onCollectionChange_}">
          ${this.collections_.map(item => html`
            <option value="${item.id}" ?selected="${item.id === this.collectionId_}">${item.title}</option>`)}
        </select>
        <button class="secondary" ?disabled="${this.busy_ || !this.collectionId_}"
            @click="${this.onAddActiveTabClick_}">${this.i18n('addActiveTab')}</button>
      </div>
      ${this.collectionId_ && this.activeItems_.length === 0 ? html`
        <p class="empty">${this.i18n('collectionEmpty')}</p>` : ''}
      <ul class="list collection">
        ${this.activeItems_.map((item, index) => html`
          <li><button class="row" data-index="${index}" @click="${this.onCollectionItemClick_}">
            <span class="glyph" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"></path><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"></path></svg></span>
            <span class="title">${item.title}</span>
            <span class="meta">${item.url}</span>
          </button></li>`)}
      </ul>`}
  </section>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
