// Nexus One — panel boczny asystenta: rozmowy, odpowiedzi strumieniowe, podsumowanie i tłumaczenie bieżącej
// strony na jawne żądanie (AS-1, AS-3, ADR-0028); tryb lokalny z Ollamą na urządzeniu (AS-4, ADR-0030).

import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {AssistantBrowserProxy} from './browser_proxy.js';
import {getCss} from './assistant_app.css.js';
import {getHtml} from './assistant_app.html.js';
import {Task} from './nexus_assistant.mojom-webui.js';
import type {ChatMessage, Conversation} from './nexus_assistant.mojom-webui.js';

const ERRORS: Record<string, string> = {
  not_signed_in: 'Zaloguj się kontem Nexus, aby korzystać z asystenta.',
  quota_exceeded: 'Wyczerpano miesięczny limit asystenta w Twoim planie.',
  provider_unavailable: 'Wybrany model jest chwilowo niedostępny.',
  provider_error: 'Dostawca modelu zwrócił błąd. Spróbuj ponownie.',
  page_unreadable: 'Nie udało się odczytać treści tej strony.',
  no_page: 'Brak otwartej karty do podsumowania.',
  network: 'Brak połączenia z usługą asystenta.',
  busy: 'Poczekaj na zakończenie bieżącej odpowiedzi.',
  local_unavailable:
      'Ollama nie odpowiada na tym urządzeniu. Uruchom ją (ollama serve) i pobierz model.',
  local_error: 'Lokalny model zwrócił błąd. Sprawdź, czy model jest pobrany.',
  local_model_required: 'Wybierz model lokalny.',
  local_no_models: 'Ollama nie ma pobranych modeli (ollama pull <model>).',
};

// Preferencje trybu lokalnego dotyczą urządzenia, więc zostają w pamięci strony panelu (localStorage profilu),
// a nie w synchronizowanych ustawieniach.
const LOCAL_MODE_KEY = 'nexus.assistant.localMode';
const LOCAL_MODEL_KEY = 'nexus.assistant.localModel';

const errorText = (code: string) =>
    ERRORS[code] ?? `Asystent zgłosił błąd (${code}).`;

export class NexusAssistantAppElement extends CrLitElement {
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
      this.error_ = errorText(code);
    });
    await this.refresh_();
    this.proxy_.showUi();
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
      this.error_ = result.error ? errorText(result.error) :
          result.models.length === 0 ? errorText('local_no_models') :
                                       '';
      this.loading_ = false;
      return;
    }
    const state = await this.proxy_.getState();
    this.accountEmail_ = state.accountEmail ?? '';
    this.conversations_ = state.conversations;
    this.error_ = state.error ? errorText(state.error) : '';
    this.loading_ = false;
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
    this.error_ = result.error ? errorText(result.error) : '';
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
      this.error_ = errorText(result.error ?? 'error');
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
    const label = task === Task.kSummarize ? 'Podsumuj tę stronę.' :
        task === Task.kTranslate ?
                                             `Przetłumacz tę stronę (${targetLanguage}).` :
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
