// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/sidebar/sidebar_backup_element.ts
// Responsibility:   Implements sidebar_backup_element.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — wspólna podstawa panelu bocznego: stan operacji, błędy, pobrania i kopie zapasowe w Nexus Cloud
// (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”, ADR-0040). Sekcje historii, notatek i kolekcji dokłada NexusSidebarAppElement.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {SidebarBrowserProxy} from './browser_proxy.js';
import type {Backup, Download, Failure, RestoreSummary} from './nexus_sidebar.mojom-webui.js';
import {ERRORS} from './sidebar_model.js';

const NexusSidebarBackupElementBase = I18nMixinLit(CrLitElement);

export class NexusSidebarBackupElement extends NexusSidebarBackupElementBase {
  static override get properties() {
    return {
      busy_: {type: Boolean},
      error_: {type: String},
      status_: {type: String},
      downloads_: {type: Array},
      backups_: {type: Array},
      passphrase_: {type: String},
      restoreSummary_: {type: Object},
    };
  }

  protected accessor busy_: boolean = false;
  protected accessor error_: string = '';
  protected accessor status_: string = '';
  protected accessor downloads_: Download[] = [];
  protected accessor backups_: Backup[] = [];
  // Pole zawiera frazę synchronizacji do kopii — tylko w pamięci strony, czyszczoną po operacji.
  protected accessor passphrase_: string = '';
  protected accessor restoreSummary_: RestoreSummary|null = null;
  protected readonly proxy_ = SidebarBrowserProxy.getInstance();

  protected showFailure_(failure: Failure|null): boolean {
    if (!failure) {
      return false;
    }
    this.error_ = this.i18n(ERRORS[failure.code] ?? 'errorGeneric');
    return true;
  }

  // Pobrania i kopie zapasowe (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”, ADR-0040).
  protected async loadCloudExtras_() {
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
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
