// Nexus One — szablon panelu asystenta.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusAssistantAppElement} from './assistant_app.js';

export function getHtml(this: NexusAssistantAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
${this.loading_ ? html`<p class="status" role="status">Ładowanie…</p>` : ''}
${!this.loading_ && this.accountEmail_ === '' ? html`
  <section class="signin">
    <h1>Asystent Nexus</h1>
    <p>Asystent działa na koncie Nexus: rozmowy, limity planu i własne klucze dostawców.</p>
    <button @click="${this.onSignInClick_}">Zaloguj się</button>
  </section>` : ''}
${!this.loading_ && this.accountEmail_ !== '' ? html`
  <header>
    <select aria-label="Rozmowa" @change="${this.onConversationChange_}"
        .value="${this.activeId_}">
      <option value="">Nowa rozmowa</option>
      ${this.conversations_.map(item => html`
        <option value="${item.id}">${item.title}</option>`)}
    </select>
    <button class="icon" title="Nowa rozmowa" aria-label="Nowa rozmowa"
        @click="${this.onNewConversationClick_}">+</button>
  </header>
  <div class="page-actions">
    <button ?disabled="${this.streaming_}" @click="${this.onSummarizeClick_}">
      Podsumuj stronę
    </button>
    <button ?disabled="${this.streaming_}" @click="${this.onTranslateClick_}">
      Przetłumacz stronę
    </button>
  </div>
  <ol class="messages" aria-live="polite">
    ${this.messages_.map(message => html`
      <li class="${message.role}">${message.content}</li>`)}
  </ol>
  ${this.error_ ? html`<p class="error" role="alert">${this.error_}</p>` : ''}
  <form @submit="${this.onPromptSubmit_}">
    <textarea name="prompt" rows="3" placeholder="Zapytaj asystenta…"
        aria-label="Wiadomość"></textarea>
    ${this.streaming_ ? html`
      <button type="button" @click="${this.onStopClick_}">Zatrzymaj</button>` :
      html`<button type="submit">Wyślij</button>`}
  </form>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}
