// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/workspaces/workspaces_app.ts
// Responsibility:   Implements workspaces_app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — strona Workspaces: zapisane grupy kart, ich odtwarzanie i zapis bieżącego okna (wymaganie PRD „Workspaces”, ADR-0033).
// Synchronizację między urządzeniami zapewnia typ SAVED_TAB_GROUP konta Nexus.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {WorkspacesBrowserProxy} from './browser_proxy.js';
import type {Workspace} from './nexus_workspaces.mojom-webui.js';
import {getCss} from './workspaces_app.css.js';
import {getHtml} from './workspaces_app.html.js';

// Słownik mapuje kod błędu z przeglądarki na klucz napisu.
const ERRORS: Record<string, string> = {
  no_tabs: 'errorNoTabs',
};

const NexusWorkspacesAppElementBase = I18nMixinLit(CrLitElement);

export class NexusWorkspacesAppElement extends NexusWorkspacesAppElementBase {
  static get is() {
    return 'nexus-workspaces-app';
  }

  static override get styles() {
    return getCss();
  }

  override render() {
    return getHtml.bind(this)();
  }

  static override get properties() {
    return {
      workspaces_: {type: Array},
      error_: {type: String},
    };
  }

  protected accessor workspaces_: Workspace[] = [];
  protected accessor error_: string = '';
  private readonly proxy_ = WorkspacesBrowserProxy.getInstance();

  override async connectedCallback() {
    super.connectedCallback();
    this.proxy_.callbackRouter.onWorkspacesChanged.addListener(() => {
      void this.refresh_();
    });
    await this.refresh_();
  }

  private async refresh_() {
    this.workspaces_ = await this.proxy_.getWorkspaces();
  }

  protected metaLabel_(workspace: Workspace): string {
    return workspace.open ?
        `${workspace.tabCountLabel} · ${this.i18n('openState')}` :
        workspace.tabCountLabel;
  }

  protected async onSaveSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const input = form.elements.namedItem('title') as HTMLInputElement;
    const title = input.value.trim() || this.i18n('defaultName');
    const error = await this.proxy_.saveCurrentWindow(title);
    this.error_ = error ? this.i18n(ERRORS[error] ?? 'errorNoTabs') : '';
    if (!error) {
      input.value = '';
    }
  }

  protected onOpenClick_(event: Event) {
    this.proxy_.openWorkspace(
        (event.currentTarget as HTMLElement).dataset['id'] ?? '');
  }

  protected onDeleteClick_(event: Event) {
    this.proxy_.deleteWorkspace(
        (event.currentTarget as HTMLElement).dataset['id'] ?? '');
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-workspaces-app': NexusWorkspacesAppElement;
  }
}

customElements.define(NexusWorkspacesAppElement.is, NexusWorkspacesAppElement);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
