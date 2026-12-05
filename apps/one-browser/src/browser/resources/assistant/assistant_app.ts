// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/assistant/assistant_app.ts
// Responsibility:   Implements assistant_app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — panel boczny asystenta: rozmowy, odpowiedzi strumieniowe, podsumowanie i tłumaczenie bieżącej
// strony na jawne żądanie (PRD „Czat ze streamingiem”, „Podsumowanie strony”, ADR-0028); tryb lokalny z Ollamą na urządzeniu (PRD „Tryb lokalny (Ollama)”, ADR-0030).

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {AssistantBrowserProxy} from './browser_proxy.js';
import {getCss} from './assistant_app.css.js';
import {getHtml} from './assistant_app.html.js';
import {Task} from './nexus_assistant.mojom-webui.js';
import type {ChatMessage, Conversation} from './nexus_assistant.mojom-webui.js';

// Słownik mapuje kod błędu z przeglądarki albo usługi na klucz napisu (loadTimeData).
const ERRORS: Record<string, string> = {
  not_signed_in: 'errorNotSignedIn',
  quota_exceeded: 'errorQuota',
  provider_unavailable: 'errorProviderUnavailable',
  provider_error: 'errorProvider',
  page_unreadable: 'errorPageUnreadable',
  no_page: 'errorNoPage',
  network: 'errorNetwork',
  busy: 'errorBusy',
  local_unavailable: 'errorLocalUnavailable',
  local_error: 'errorLocal',
  local_model_required: 'errorLocalModelRequired',
  local_no_models: 'errorLocalNoModels',
};

// Preferencje trybu lokalnego dotyczą urządzenia, więc zostają w pamięci strony panelu (localStorage profilu),
// a nie w synchronizowanych ustawieniach.
const LOCAL_MODE_KEY = 'nexus.assistant.localMode';
const LOCAL_MODEL_KEY = 'nexus.assistant.localModel';


const NexusAssistantAppElementBase = I18nMixinLit(CrLitElement);

export class NexusAssistantAppElement extends NexusAssistantAppElementBase {
  static get is() {
    return 'nexus-assistant-app';
  }

  static override get styles() {
    return getCss();
  }

  override render() {
    return getHtml.bind(this)();
  }

  static override get properties() {
    return {
      loading_: {type: Boolean},
      accountEmail_: {type: String},
      conversations_: {type: Array},
      activeId_: {type: String},
      messages_: {type: Array},
      streaming_: {type: Boolean},
      error_: {type: String},
      localMode_: {type: Boolean},
      localModels_: {type: Array},
      localModel_: {type: String},
      draft_: {type: String},
    };
  }

  protected accessor loading_: boolean = true;
  protected accessor accountEmail_: string = '';
  protected accessor conversations_: Conversation[] = [];
  protected accessor activeId_: string = '';
  protected accessor messages_: ChatMessage[] = [];
  protected accessor streaming_: boolean = false;
  protected accessor error_: string = '';
  protected accessor localMode_: boolean = false;
  protected accessor localModels_: string[] = [];
  protected accessor localModel_: string = '';
  // Treść pola wiadomości przekazana z nowej karty, zanim rozmowa była możliwa.
  protected accessor draft_: string = '';
  private readonly proxy_ = AssistantBrowserProxy.getInstance();

  override async connectedCallback() {
    super.connectedCallback();
    const router = this.proxy_.callbackRouter;
    router.onStreamStart.addListener(() => {
      this.messages_ = [...this.messages_, {role: 'assistant', content: ''}];
    });
    router.onStreamDelta.addListener((text: string) => {
      const last = this.messages_.at(-1);
      if (last) {
        this.messages_ = [
          ...this.messages_.slice(0, -1),
          {...last, content: last.content + text},
        ];
      }
    });
    router.onStreamDone.addListener(() => {
      this.streaming_ = false;
    });
    router.onStreamError.addListener((code: string) => {
      this.streaming_ = false;
      this.error_ = this.errorText_(code);
    });
    router.onPromptQueued.addListener(() => {
      void this.takePendingPrompt_();
    });
    await this.refresh_();
    this.proxy_.showUi();
    await this.takePendingPrompt_();
  }

  // Pytanie z nowej karty: wysyłane od razu, gdy rozmowa jest możliwa; bez konta i bez trybu lokalnego
  // trafia do pola wiadomości, żeby nie zginęło po zalogowaniu.
  private async takePendingPrompt_() {
    const prompt = await this.proxy_.takePendingPrompt();
    if (prompt === null) {
      return;
    }
    if (this.isChatVisible_() && !this.streaming_) {
      await this.send_(prompt, Task.kChat, false, null);
      return;
    }
    this.draft_ = prompt;
  }

  private async refresh_() {
    this.loading_ = true;
    this.localMode_ = window.localStorage.getItem(LOCAL_MODE_KEY) === 'true';
    this.messages_ = [];
    this.activeId_ = '';
    if (this.localMode_) {
      const result = await this.proxy_.getLocalModels();
      this.localModels_ = result.models;
      const saved = window.localStorage.getItem(LOCAL_MODEL_KEY) ?? '';
      this.localModel_ =
          result.models.includes(saved) ? saved : (result.models[0] ?? '');
      this.error_ = result.error ? this.errorText_(result.error) :
          result.models.length === 0 ? this.errorText_('local_no_models') :
                                       '';
      this.loading_ = false;
      return;
    }
    const state = await this.proxy_.getState();
    this.accountEmail_ = state.accountEmail ?? '';
    this.conversations_ = state.conversations;
    this.error_ = state.error ? this.errorText_(state.error) : '';
    this.loading_ = false;
  }

  private errorText_(code: string): string {
    const key = ERRORS[code];
    return key ? this.i18n(key) : this.i18n('errorGeneric', code);
  }

  protected isChatVisible_(): boolean {
    return !this.loading_ && (this.localMode_ || this.accountEmail_ !== '');
  }

  protected async onLocalModeChange_(event: Event) {
    const enabled = (event.target as HTMLInputElement).checked;
    window.localStorage.setItem(LOCAL_MODE_KEY, String(enabled));
    await this.refresh_();
  }

  protected onLocalModelChange_(event: Event) {
    this.localModel_ = (event.target as HTMLSelectElement).value;
    window.localStorage.setItem(LOCAL_MODEL_KEY, this.localModel_);
    this.messages_ = [];
  }

  protected onSignInClick_() {
    this.proxy_.openSignIn();
  }

  protected async onConversationChange_(event: Event) {
    const id = (event.target as HTMLSelectElement).value;
    this.activeId_ = id;
    this.messages_ = [];
    if (id === '') {
      return;
    }
    const result = await this.proxy_.openConversation(id);
    this.messages_ = result.messages;
    this.error_ = result.error ? this.errorText_(result.error) : '';
  }

  protected async onNewConversationClick_() {
    if (this.localMode_) {
      // Rozmowa lokalna istnieje tylko w pamięci panelu.
      this.messages_ = [];
      this.error_ = '';
      return;
    }
    const result = await this.proxy_.newConversation(null);
    if (result.conversation) {
      this.conversations_ = [result.conversation, ...this.conversations_];
      this.activeId_ = result.conversation.id;
      this.messages_ = [];
    } else {
      this.error_ = this.errorText_(result.error ?? 'error');
    }
  }

  private async ensureConversation_(): Promise<string|null> {
    if (this.activeId_ !== '') {
      return this.activeId_;
    }
    await this.onNewConversationClick_();
    return this.activeId_ === '' ? null : this.activeId_;
  }

  private async send_(
      content: string, task: Task, includePage: boolean,
      targetLanguage: string|null) {
    if (this.streaming_) {
      return;
    }
    const label = task === Task.kSummarize ?
        this.i18n('summarizeRequest') :
        task === Task.kTranslate ?
        this.i18n('translateRequest', targetLanguage ?? '') :
        content;
    if (this.localMode_) {
      const history = this.messages_;
      this.error_ = '';
      this.streaming_ = true;
      this.messages_ = [...history, {role: 'user', content: label}];
      this.proxy_.sendLocalMessage(
          this.localModel_, history, label, task, includePage, targetLanguage);
      return;
    }
    const id = await this.ensureConversation_();
    if (id === null) {
      return;
    }
    this.error_ = '';
    this.streaming_ = true;
    this.messages_ = [...this.messages_, {role: 'user', content: label}];
    this.proxy_.sendMessage(id, content, task, includePage, targetLanguage);
  }

  protected onPromptSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const input = form.elements.namedItem('prompt') as HTMLTextAreaElement;
    const content = input.value.trim();
    if (content === '') {
      return;
    }
    input.value = '';
    this.draft_ = '';
    void this.send_(content, Task.kChat, false, null);
  }

  protected onSummarizeClick_() {
    void this.send_('', Task.kSummarize, true, null);
  }

  protected onTranslateClick_() {
    void this.send_('', Task.kTranslate, true, navigator.language || 'pl');
  }

  protected onStopClick_() {
    this.proxy_.cancelMessage();
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-assistant-app': NexusAssistantAppElement;
  }
}

customElements.define(NexusAssistantAppElement.is, NexusAssistantAppElement);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
