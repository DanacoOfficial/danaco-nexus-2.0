// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/sidebar/browser_proxy.ts
// Responsibility:   Implements browser_proxy.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — most panelu Nexus do przeglądarki (Mojo, ADR-0038). Strona nie ma dostępu do sieci ani tokenów.

import {PageHandlerFactory, PageHandlerRemote} from './nexus_sidebar.mojom-webui.js';
import type {Backup, CloudNode, Collection, Download, Failure, HistoryEntry, RestoreSummary, SidebarState} from './nexus_sidebar.mojom-webui.js';

export class SidebarBrowserProxy {
  private readonly handler: PageHandlerRemote = new PageHandlerRemote();

  constructor() {
    PageHandlerFactory.getRemote().createPageHandler(
        this.handler.$.bindNewPipeAndPassReceiver());
  }

  showUi() {
    this.handler.showUI();
  }

  async getState(): Promise<SidebarState> {
    return (await this.handler.getState()).state;
  }

  openSignIn() {
    this.handler.openSignIn();
  }

  async queryHistory(query: string): Promise<HistoryEntry[]> {
    return (await this.handler.queryHistory(query)).entries;
  }

  async listFolder(folderId: string|null):
      Promise<{nodes: CloudNode[], failure: Failure|null}> {
    return await this.handler.listFolder(folderId);
  }

  downloadFile(nodeId: string) {
    this.handler.downloadFile(nodeId);
  }

  async listNotes(): Promise<{notes: CloudNode[], failure: Failure|null}> {
    return await this.handler.listNotes();
  }

  async readNote(noteId: string):
      Promise<{text: string|null, failure: Failure|null}> {
    return await this.handler.readNote(noteId);
  }

  async saveNote(noteId: string|null, title: string, text: string):
      Promise<{note: CloudNode|null, failure: Failure|null}> {
    return await this.handler.saveNote(noteId, title, text);
  }

  async listCollections():
      Promise<{collections: Collection[], failure: Failure|null}> {
    return await this.handler.listCollections();
  }

  async createCollection(title: string):
      Promise<{collection: Collection|null, failure: Failure|null}> {
    return await this.handler.createCollection(title);
  }

  async addActiveTab(collectionId: string):
      Promise<{collection: Collection|null, failure: Failure|null}> {
    return await this.handler.addActiveTab(collectionId);
  }

  openUrl(url: string) {
    this.handler.openUrl(url);
  }

  async listDownloads(): Promise<Download[]> {
    return (await this.handler.listDownloads()).downloads;
  }

  async saveDownload(downloadId: string):
      Promise<{node: CloudNode|null, failure: Failure|null}> {
    return await this.handler.saveDownload(downloadId);
  }

  async listBackups(): Promise<{backups: Backup[], failure: Failure|null}> {
    return await this.handler.listBackups();
  }

  async createBackup(passphrase: string):
      Promise<{backup: Backup|null, failure: Failure|null}> {
    return await this.handler.createBackup(passphrase);
  }

  async restoreBackup(nodeId: string, passphrase: string):
      Promise<{summary: RestoreSummary|null, failure: Failure|null}> {
    return await this.handler.restoreBackup(nodeId, passphrase);
  }

  openExtensionPage(extensionId: string) {
    this.handler.openExtensionPage(extensionId);
  }

  private static instance: SidebarBrowserProxy|null = null;

  static getInstance(): SidebarBrowserProxy {
    return SidebarBrowserProxy.instance ??= new SidebarBrowserProxy();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
