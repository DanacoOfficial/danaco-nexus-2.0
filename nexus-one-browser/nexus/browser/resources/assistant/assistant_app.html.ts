// Nexus One — szablon panelu asystenta.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusAssistantAppElement} from './assistant_app.js';

export function getHtml(this: NexusAssistantAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
${this.loading_ ? html`<p class="status" role="status">${this.i18n('loading')}</p>` : ''}
${!this.loading_ ? html`
  <label class="mode">
    <input type="checkbox" name="local-mode" .checked="${this.localMode_}"
        @change="${this.onLocalModeChange_}">
    ${this.i18n('localMode')}
  </label>` : ''}
${!this.loading_ && !this.localMode_ && this.accountEmail_ === '' ? html`
  <section class="signin">
    <h1>${this.i18n('assistantName')}</h1>
    <p>${this.i18n('signinIntro')}</p>
    <button @click="${this.onSignInClick_}">${this.i18n('signin')}</button>
  </section>` : ''}
${!this.loading_ && this.localMode_ ? html`
  <header>
    <select aria-label="${this.i18n('localModel')}" name="local-model"
        @change="${this.onLocalModelChange_}" .value="${this.localModel_}">
      ${this.localModels_.map(model => html`
        <option value="${model}">${model}</option>`)}
    </select>
    <button class="icon" title="${this.i18n('newConversation')}"
        aria-label="${this.i18n('newConversation')}"
        @click="${this.onNewConversationClick_}">+</button>
  </header>` : ''}
${!this.loading_ && !this.localMode_ && this.accountEmail_ !== '' ? html`
  <header>
    <select aria-label="${this.i18n('conversation')}" @change="${this.onConversationChange_}"
        .value="${this.activeId_}">
      <option value="">${this.i18n('newConversation')}</option>
      ${this.conversations_.map(item => html`
        <option value="${item.id}">${item.title}</option>`)}
    </select>
    <button class="icon" title="${this.i18n('newConversation')}"
        aria-label="${this.i18n('newConversation')}"
        @click="${this.onNewConversationClick_}">+</button>
  </header>` : ''}
${this.isChatVisible_() ? html`
  <div class="page-actions">
    <button ?disabled="${this.streaming_}" @click="${this.onSummarizeClick_}">
      ${this.i18n('summarize')}
    </button>
    <button ?disabled="${this.streaming_}" @click="${this.onTranslateClick_}">
      ${this.i18n('translate')}
    </button>
  </div>
  <ol class="messages" aria-live="polite">
    ${this.messages_.map(message => html`
      <li class="${message.role}">${message.content}</li>`)}
  </ol>` : ''}
${!this.loading_ && this.error_ ? html`
  <p class="error" role="alert">${this.error_}</p>` : ''}
${this.isChatVisible_() ? html`
  <form @submit="${this.onPromptSubmit_}">
    <textarea name="prompt" rows="3" placeholder="${this.i18n('prompt')}"
        .value="${this.draft_}"
        aria-label="${this.i18n('message')}"></textarea>
    ${this.streaming_ ? html`
      <button type="button" @click="${this.onStopClick_}">${this.i18n('stop')}</button>` :
      html`<button type="submit">${this.i18n('send')}</button>`}
  </form>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}
