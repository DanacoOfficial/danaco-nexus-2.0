// Nexus One — szablon strony chrome://nexus-signin (logowanie OIDC Nexusa, ADR-0050).

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusSigninAppElement} from './signin_app.js';

export function getHtml(this: NexusSigninAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
${this.step_ === 'start' ? html`
  <form>
    <h1>${this.i18n('heading')}</h1>
    <p>${this.i18n('intro')}</p>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="button" class="start" @click="${this.onStartClick_}">${this.i18n('start')}</button>
  </form>` : ''}
${this.step_ === 'waiting' ? html`
  <form>
    <h1>${this.i18n('heading')}</h1>
    <p role="status">${this.i18n('waiting')}</p>
    <button type="button" class="start" @click="${this.onStartClick_}">${this.i18n('start')}</button>
  </form>` : ''}
${this.step_ === 'passphrase' ? html`
  <form @submit="${this.onPassphraseSubmit_}">
    <h1>${this.i18n('passphraseHeading')}</h1>
    <p>${this.i18n('authorized', this.email_)}</p>
    <p>${this.i18n('passphraseIntro')}</p>
    <label>${this.i18n('passphrase')}<input name="passphrase" type="password" autocomplete="new-password" minlength="12" required></label>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="submit">${this.i18n('turnOnSync')}</button>
  </form>` : ''}
${this.step_ === 'working' ? html`
  <form><button disabled>${this.i18n('working')}</button></form>` : ''}
${this.step_ === 'done' ? html`
  <form>
    <h1>${this.i18n('doneHeading')}</h1>
    <p>${this.i18n('doneAccount', this.email_)}</p>
  </form>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}
