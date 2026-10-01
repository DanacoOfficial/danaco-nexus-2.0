// Nexus One — panel boczny Nexus: historia (lokalna), chmura, notatki i kolekcje w Nexus Cloud (BR-3, ADR-0038).

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';
import type {PropertyValues} from '//resources/lit/v3_0/lit.rollup.js';

import {SidebarBrowserProxy} from './browser_proxy.js';
import {getCss} from './sidebar_app.css.js';
import {getHtml} from './sidebar_app.html.js';
import type {Backup, CloudNode, Collection, CollectionItem, Download, Failure, HistoryEntry, RestoreSummary} from './nexus_sidebar.mojom-webui.js';

export type Section = 'history'|'cloud'|'notes'|'collections';

// Kod błędu z przeglądarki albo usługi → klucz napisu (loadTimeData).
const ERRORS: Record<string, string> = {
  not_signed_in: 'errorNotSignedIn',
  network: 'errorNetwork',
  no_page: 'errorNoPage',
  too_large: 'errorTooLarge',
  quota_exceeded: 'errorQuota',
  file_too_large: 'errorTooLarge',
  name_taken: 'errorNameTaken',
  wrong_passphrase: 'errorWrongPassphrase',
  passphrase_too_short: 'errorPassphraseTooShort',
  busy: 'errorBusy',
  invalid_backup: 'errorInvalidBackup',
  not_found: 'errorNotFound',
  file_infected: 'errorInfected',
  scan_unavailable: 'errorScanUnavailable',
};

// Ostatnio otwarta sekcja jest preferencją urządzenia (localStorage profilu), nie synchronizowanym ustawieniem.
const SECTION_KEY = 'nexus.sidebar.section';

const PAGE_SECTIONS: Record<string, Section> = {
  'cloud': 'cloud',
  'collections': 'collections',
};

export interface FolderCrumb {
  id: string|null;
  name: string;
}

const NexusSidebarAppElementBase = I18nMixinLit(CrLitElement);

export class NexusSidebarAppElement extends NexusSidebarAppElementBase {
  static get is() {
    return 'nexus-sidebar-app';
  }

  static override get styles() {
    return getCss();
  }

  override render() {
    return getHtml.bind(this)();
  }

  static override get properties() {
    return {
      section_: {type: String},
      needsAccount_: {type: Boolean},
      accountEmail_: {type: String},
      busy_: {type: Boolean},
      error_: {type: String},
      status_: {type: String},
      historyQuery_: {type: String},
      history_: {type: Array},
      folders_: {type: Array},
      nodes_: {type: Array},
      notes_: {type: Array},
      noteId_: {type: String},
      noteTitle_: {type: String},
      noteText_: {type: String},
      collections_: {type: Array},
      collectionId_: {type: String},
      activeItems_: {type: Array},
      newCollectionTitle_: {type: String},
      downloads_: {type: Array},
      backups_: {type: Array},
      passphrase_: {type: String},
      restoreSummary_: {type: Object},
    };
  }

  protected readonly sections_: Section[] = ['history', 'cloud', 'notes', 'collections'];
  protected accessor section_: Section = 'history';
  // Chmura, notatki i kolekcje wymagają konta; wyliczane w willUpdate.
  protected accessor needsAccount_: boolean = false;
  protected accessor accountEmail_: string = '';
  protected accessor busy_: boolean = false;
  protected accessor error_: string = '';
  protected accessor status_: string = '';
  protected accessor historyQuery_: string = '';
  protected accessor history_: HistoryEntry[] = [];
  protected accessor folders_: FolderCrumb[] = [];
  protected accessor nodes_: CloudNode[] = [];
  protected accessor notes_: CloudNode[] = [];
  protected accessor noteId_: string = '';
  protected accessor noteTitle_: string = '';
  protected accessor noteText_: string = '';
  protected accessor collections_: Collection[] = [];
  protected accessor collectionId_: string = '';
  // Pozycje wybranej kolekcji; wyliczane w willUpdate.
  protected accessor activeItems_: CollectionItem[] = [];
  protected accessor newCollectionTitle_: string = '';
  protected accessor downloads_: Download[] = [];
  protected accessor backups_: Backup[] = [];
  // Fraza synchronizacji do kopii — tylko w pamięci strony, czyszczona po operacji.
  protected accessor passphrase_: string = '';
  protected accessor restoreSummary_: RestoreSummary|null = null;
  private readonly proxy_ = SidebarBrowserProxy.getInstance();

  override async connectedCallback() {
    super.connectedCallback();
    // Pełne strony nexus://cloud i nexus://collections otwierają swoją sekcję; panel boczny — ostatnio używaną.
    const pageSection = PAGE_SECTIONS[window.location.host];
    try {
      const saved = pageSection ?? window.localStorage.getItem(SECTION_KEY);
      if (saved === 'history' || saved === 'cloud' || saved === 'notes' ||
          saved === 'collections') {
        this.section_ = saved;
      }
    } catch {
      // Bez dostępu do localStorage panel startuje od historii.
    }
    this.proxy_.showUi();
    await this.loadSection_();
  }

  override willUpdate(changedProperties: PropertyValues<this>) {
    super.willUpdate(changedProperties);
    const changed = changedProperties as Map<PropertyKey, unknown>;
    if (changed.has('section_') || changed.has('accountEmail_')) {
      this.needsAccount_ = this.computeNeedsAccount_();
    }
    if (changed.has('collections_') || changed.has('collectionId_')) {
      this.activeItems_ =
          this.collections_.find(item => item.id === this.collectionId_)?.items ?? [];
    }
  }

  private computeNeedsAccount_(): boolean {
    return this.section_ !== 'history' && this.accountEmail_ === '';
  }

  protected formatTime_(millis: number): string {
    return new Date(millis).toLocaleString(document.documentElement.lang);
  }

  protected formatSize_(bytes: bigint|number): string {
    const value = Number(bytes);
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let unit = 0;
    let size = value;
    while (size >= 1024 && unit < units.length - 1) {
      size /= 1024;
      unit++;
    }
    return `${unit === 0 ? size : size.toFixed(1)} ${units[unit]}`;
  }

  private showFailure_(failure: Failure|null): boolean {
    if (!failure) {
      return false;
    }
    this.error_ = this.i18n(ERRORS[failure.code] ?? 'errorGeneric');
    return true;
  }

  private async loadSection_() {
    this.error_ = '';
    this.status_ = '';
    // Logowanie mogło nastąpić po otwarciu panelu (strona logowania w karcie).
    this.accountEmail_ = (await this.proxy_.getState()).email ?? '';
    if (this.computeNeedsAccount_()) {
      return;
    }
    this.busy_ = true;
    try {
      switch (this.section_) {
        case 'history':
          this.history_ = await this.proxy_.queryHistory(this.historyQuery_);
          break;
        case 'cloud':
          await this.openFolder_(null, this.i18n('cloudRoot'), []);
          await this.loadCloudExtras_();
          break;
        case 'notes':
          await this.loadNotes_();
          break;
        case 'collections':
          await this.loadCollections_();
          break;
      }
    } finally {
      this.busy_ = false;
    }
  }

  protected async onSectionClick_(e: Event) {
    const section = (e.currentTarget as HTMLElement).dataset['section'] as Section;
    this.section_ = section;
    try {
      window.localStorage.setItem(SECTION_KEY, section);
    } catch {
      // Preferencja nie jest zapisywana bez localStorage.
    }
    await this.loadSection_();
  }

  protected onSignInClick_() {
    this.proxy_.openSignIn();
  }

  // Historia.
  protected async onHistorySearchInput_(e: Event) {
    this.historyQuery_ = (e.target as HTMLInputElement).value;
    this.history_ = await this.proxy_.queryHistory(this.historyQuery_);
  }

  protected onHistoryClick_(e: Event) {
    const index = Number((e.currentTarget as HTMLElement).dataset['index']);
    const entry = this.history_[index];
    if (entry) {
      this.proxy_.openUrl(entry.url);
    }
  }

  // Chmura.
  private async openFolder_(id: string|null, name: string, trail: FolderCrumb[]) {
    const {nodes, failure} = await this.proxy_.listFolder(id);
    if (this.showFailure_(failure)) {
      return;
    }
    this.folders_ = [...trail, {id, name}];
    this.nodes_ = nodes;
  }

  protected async onNodeClick_(e: Event) {
    const index = Number((e.currentTarget as HTMLElement).dataset['index']);
    const node = this.nodes_[index];
    if (!node) {
      return;
    }
    if (node.isFolder) {
      this.busy_ = true;
      try {
        await this.openFolder_(node.id, node.name, this.folders_);
      } finally {
        this.busy_ = false;
      }
    } else {
      this.proxy_.downloadFile(node.id);
      this.status_ = this.i18n('download');
    }
  }

  protected async onFolderUpClick_() {
    const trail = this.folders_.slice(0, -1);
    const parent = trail.at(-1);
    if (!parent) {
      return;
    }
    await this.openFolder_(parent.id, parent.name, trail.slice(0, -1));
  }

  // Pobrania i kopie zapasowe (CL-3, ADR-0040).
  private async loadCloudExtras_() {
    this.downloads_ = await this.proxy_.listDownloads();
    const {backups, failure} = await this.proxy_.listBackups();
    if (!this.showFailure_(failure)) {
      this.backups_ = backups;
    }
  }

  protected async onSaveDownloadClick_(e: Event) {
    const index = Number((e.currentTarget as HTMLElement).dataset['index']);
    const download = this.downloads_[index];
    if (!download) {
      return;
    }
    this.busy_ = true;
    this.error_ = '';
    try {
      const {failure} = await this.proxy_.saveDownload(download.id);
      if (!this.showFailure_(failure)) {
        this.status_ = this.i18n('savedToCloud');
      }
    } finally {
      this.busy_ = false;
    }
  }

  protected onPassphraseInput_(e: Event) {
    this.passphrase_ = (e.target as HTMLInputElement).value;
  }

  protected async onCreateBackupClick_() {
    this.busy_ = true;
    this.error_ = '';
    this.restoreSummary_ = null;
    try {
      const {failure} = await this.proxy_.createBackup(this.passphrase_);
      if (this.showFailure_(failure)) {
        return;
      }
      this.passphrase_ = '';
      this.status_ = this.i18n('backupCreated');
      const {backups} = await this.proxy_.listBackups();
      this.backups_ = backups;
    } finally {
      this.busy_ = false;
    }
  }

  protected async onRestoreBackupClick_(e: Event) {
    const index = Number((e.currentTarget as HTMLElement).dataset['index']);
    const backup = this.backups_[index];
    if (!backup) {
      return;
    }
    this.busy_ = true;
    this.error_ = '';
    this.restoreSummary_ = null;
    try {
      const {summary, failure} =
          await this.proxy_.restoreBackup(backup.nodeId, this.passphrase_);
      if (this.showFailure_(failure) || !summary) {
        return;
      }
      this.passphrase_ = '';
      this.restoreSummary_ = summary;
    } finally {
      this.busy_ = false;
    }
  }

  protected onInstallExtensionClick_(e: Event) {
    const id = (e.currentTarget as HTMLElement).dataset['id'];
    if (id) {
      this.proxy_.openExtensionPage(id);
    }
  }

  // Notatki.
  private async loadNotes_() {
    const {notes, failure} = await this.proxy_.listNotes();
    if (!this.showFailure_(failure)) {
      this.notes_ = notes;
    }
  }

  protected onNewNoteClick_() {
    this.noteId_ = '';
    this.noteTitle_ = '';
    this.noteText_ = '';
    this.status_ = '';
  }

  protected async onNoteClick_(e: Event) {
    const index = Number((e.currentTarget as HTMLElement).dataset['index']);
    const note = this.notes_[index];
    if (!note) {
      return;
    }
    this.busy_ = true;
    try {
      const {text, failure} = await this.proxy_.readNote(note.id);
      if (!this.showFailure_(failure)) {
        this.noteId_ = note.id;
        this.noteTitle_ = note.name;
        this.noteText_ = text ?? '';
        this.status_ = '';
      }
    } finally {
      this.busy_ = false;
    }
  }

  protected onNoteTitleInput_(e: Event) {
    this.noteTitle_ = (e.target as HTMLInputElement).value;
  }

  protected onNoteTextInput_(e: Event) {
    this.noteText_ = (e.target as HTMLTextAreaElement).value;
  }

  protected async onNoteSubmit_(e: Event) {
    e.preventDefault();
    this.busy_ = true;
    this.error_ = '';
    try {
      const {note, failure} = await this.proxy_.saveNote(
          this.noteId_ || null, this.noteTitle_, this.noteText_);
      if (this.showFailure_(failure) || !note) {
        return;
      }
      this.noteId_ = note.id;
      this.noteTitle_ = note.name;
      this.status_ = this.i18n('saved');
      await this.loadNotes_();
    } finally {
      this.busy_ = false;
    }
  }

  // Kolekcje.
  private async loadCollections_() {
    const {collections, failure} = await this.proxy_.listCollections();
    if (this.showFailure_(failure)) {
      return;
    }
    this.collections_ = collections;
    if (!collections.some(item => item.id === this.collectionId_)) {
      this.collectionId_ = collections[0]?.id ?? '';
    }
  }

  protected onCollectionChange_(e: Event) {
    this.collectionId_ = (e.target as HTMLSelectElement).value;
  }

  protected onNewCollectionInput_(e: Event) {
    this.newCollectionTitle_ = (e.target as HTMLInputElement).value;
  }

  protected async onCollectionSubmit_(e: Event) {
    e.preventDefault();
    const title = this.newCollectionTitle_.trim();
    if (!title) {
      return;
    }
    this.busy_ = true;
    this.error_ = '';
    try {
      const {collection, failure} = await this.proxy_.createCollection(title);
      if (this.showFailure_(failure) || !collection) {
        return;
      }
      this.newCollectionTitle_ = '';
      this.collections_ = [...this.collections_, collection];
      this.collectionId_ = collection.id;
    } finally {
      this.busy_ = false;
    }
  }

  protected async onAddActiveTabClick_() {
    if (!this.collectionId_) {
      return;
    }
    this.busy_ = true;
    this.error_ = '';
    try {
      const {collection, failure} =
          await this.proxy_.addActiveTab(this.collectionId_);
      if (this.showFailure_(failure) || !collection) {
        return;
      }
      this.collections_ = this.collections_.map(
          item => item.id === collection.id ? collection : item);
    } finally {
      this.busy_ = false;
    }
  }

  protected onCollectionItemClick_(e: Event) {
    const index = Number((e.currentTarget as HTMLElement).dataset['index']);
    const url = this.activeItems_[index]?.url;
    if (url) {
      this.proxy_.openUrl(url);
    }
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-sidebar-app': NexusSidebarAppElement;
  }
}

customElements.define(NexusSidebarAppElement.is, NexusSidebarAppElement);
