// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/workspaces/browser_proxy.ts
// Responsibility:   Implements browser_proxy.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — most strony Workspaces do przeglądarki (Mojo, ADR-0033).

import {PageCallbackRouter, PageHandlerFactory, PageHandlerRemote} from './nexus_workspaces.mojom-webui.js';
import type {Workspace} from './nexus_workspaces.mojom-webui.js';

export class WorkspacesBrowserProxy {
  readonly callbackRouter: PageCallbackRouter = new PageCallbackRouter();
  private readonly handler: PageHandlerRemote = new PageHandlerRemote();

  constructor() {
    PageHandlerFactory.getRemote().createPageHandler(
        this.callbackRouter.$.bindNewPipeAndPassRemote(),
        this.handler.$.bindNewPipeAndPassReceiver());
  }

  async getWorkspaces(): Promise<Workspace[]> {
    return (await this.handler.getWorkspaces()).workspaces;
  }

  openWorkspace(id: string) {
    this.handler.openWorkspace(id);
  }

  deleteWorkspace(id: string) {
    this.handler.deleteWorkspace(id);
  }

  async saveCurrentWindow(title: string): Promise<string|null> {
    return (await this.handler.saveCurrentWindow(title)).error;
  }

  private static instance: WorkspacesBrowserProxy|null = null;

  static getInstance(): WorkspacesBrowserProxy {
    return WorkspacesBrowserProxy.instance ??= new WorkspacesBrowserProxy();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
