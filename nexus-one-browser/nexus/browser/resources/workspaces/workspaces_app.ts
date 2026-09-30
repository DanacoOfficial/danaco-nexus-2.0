// Nexus One — strona Workspaces: zapisane grupy kart, ich odtwarzanie i zapis bieżącego okna (BR-5, ADR-0033).
// Synchronizację między urządzeniami zapewnia typ SAVED_TAB_GROUP konta Nexus.

import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {WorkspacesBrowserProxy} from './browser_proxy.js';
import type {Workspace} from './nexus_workspaces.mojom-webui.js';
import {getCss} from './workspaces_app.css.js';
import {getHtml} from './workspaces_app.html.js';

const ERRORS: Record<string, string> = {
  no_tabs: 'W tym oknie nie ma kart do zapisania (karty przypięte i już zgrupowane są pomijane).',
};

export class NexusWorkspacesAppElement extends CrLitElement {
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

  protected tabCountLabel_(workspace: Workspace): string {
    const count = workspace.tabs.length;
    const noun = count === 1 ? 'karta' :
        count % 10 >= 2 && count % 10 <= 4 &&
            (count % 100 < 12 || count % 100 > 14) ?
                                'karty' :
                                'kart';
    return `${count} ${noun}`;
  }

  protected async onSaveSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const input = form.elements.namedItem('title') as HTMLInputElement;
    const title = input.value.trim() || 'Workspace';
    const error = await this.proxy_.saveCurrentWindow(title);
    this.error_ = error ? (ERRORS[error] ?? error) : '';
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
