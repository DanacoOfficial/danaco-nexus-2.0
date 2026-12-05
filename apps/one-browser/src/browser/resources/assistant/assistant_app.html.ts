// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/assistant/assistant_app.html.ts
// Responsibility:   Implements assistant_app.html.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — szablon panelu asystenta (projekt okna ADR-0047): wybór rozmowy, dymki, pole wiadomości z akcjami
// strony i wysyłaniem, karta logowania; tryb lokalny (ADR-0030) jako przełącznik pod polem.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusAssistantAppElement} from './assistant_app.js';

export function getHtml(this: NexusAssistantAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
${this.loading_ ? html`<p class="status" role="status">${this.i18n('loading')}</p>` : ''}
${!this.loading_ && !this.localMode_ && this.accountEmail_ === '' ? html`
  <section class="signin">
    <img src="nexus_symbol.svg" alt="">
    <h1>${this.i18n('assistantName')}</h1>
    <p>${this.i18n('signinIntro')}</p>
    <button class="cta" @click="${this.onSignInClick_}">${this.i18n('signin')}</button>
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
  <ol class="messages" aria-live="polite">
    ${this.messages_.map(message => html`
      <li class="${message.role}">${message.content}</li>`)}
  </ol>` : ''}
${!this.loading_ && this.error_ ? html`
  <p class="error" role="alert">${this.error_}</p>` : ''}
${this.isChatVisible_() ? html`
  <form class="composer" @submit="${this.onPromptSubmit_}">
    <textarea name="prompt" rows="2" placeholder="${this.i18n('prompt')}"
        .value="${this.draft_}"
        aria-label="${this.i18n('message')}"></textarea>
    <div class="composer-row">
      <button type="button" class="pill" ?disabled="${this.streaming_}"
          @click="${this.onSummarizeClick_}">${this.i18n('summarize')}</button>
      <button type="button" class="pill" ?disabled="${this.streaming_}"
          @click="${this.onTranslateClick_}">${this.i18n('translate')}</button>
      ${this.streaming_ ? html`
        <button type="button" class="send stop" aria-label="${this.i18n('stop')}"
            title="${this.i18n('stop')}" @click="${this.onStopClick_}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10"
              rx="2"/></svg></button>` : html`
        <button type="submit" class="send" aria-label="${this.i18n('send')}"
            title="${this.i18n('send')}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>
        </button>`}
    </div>
  </form>` : ''}
${!this.loading_ ? html`
  <label class="mode">
    <input type="checkbox" name="local-mode" .checked="${this.localMode_}"
        @change="${this.onLocalModeChange_}">
    ${this.i18n('localMode')}
  </label>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
