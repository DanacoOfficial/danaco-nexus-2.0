// Nexus One — szablon strony chrome://nexus-signin.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusSigninAppElement} from './signin_app.js';

export function getHtml(this: NexusSigninAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
${this.step_ === 'credentials' ? html`
  <form @submit="${this.onCredentialsSubmit_}">
    <h1>${this.i18n('heading')}</h1>
    <p>${this.i18n('intro')}</p>
    <label>${this.i18n('email')}<input name="email" type="email" autocomplete="username" required></label>
    <label>${this.i18n('password')}<input name="password" type="password" autocomplete="current-password" required></label>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="submit">${this.i18n('next')}</button>
  </form>` : ''}
${this.step_ === 'mfa' ? html`
  <form @submit="${this.onMfaSubmit_}">
    <h1>${this.i18n('mfaHeading')}</h1>
    <p>${this.mfaHint_()}</p>
    <label>${this.i18n('code')}<input name="code" autocomplete="one-time-code" required></label>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="submit">${this.i18n('confirm')}</button>
  </form>` : ''}
${this.step_ === 'passphrase' ? html`
  <form @submit="${this.onPassphraseSubmit_}">
    <h1>${this.i18n('passphraseHeading')}</h1>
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
    <p>${this.i18n('doneAccount', this.signedInEmail_)}</p>
  </form>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}
