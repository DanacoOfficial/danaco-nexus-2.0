// Nexus One — szablon strony chrome://nexus-signin.

import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {NexusSigninAppElement} from './signin_app.js';

export function getHtml(this: NexusSigninAppElement) {
  // clang-format off
  return html`<!--_html_template_start_-->
${this.step_ === 'credentials' ? html`
  <form @submit="${this.onCredentialsSubmit_}">
    <h1>Zaloguj się do Nexus One</h1>
    <p>Konto Nexus synchronizuje zakładki, hasła, historię i karty między urządzeniami.</p>
    <label>E-mail<input name="email" type="email" autocomplete="username" required></label>
    <label>Hasło<input name="password" type="password" autocomplete="current-password" required></label>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="submit">Dalej</button>
  </form>` : ''}
${this.step_ === 'mfa' ? html`
  <form @submit="${this.onMfaSubmit_}">
    <h1>Weryfikacja dwuetapowa</h1>
    <p>${this.mfaHint_()}</p>
    <label>Kod<input name="code" autocomplete="one-time-code" required></label>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="submit">Potwierdź</button>
  </form>` : ''}
${this.step_ === 'passphrase' ? html`
  <form @submit="${this.onPassphraseSubmit_}">
    <h1>Fraza synchronizacji</h1>
    <p>Dane synchronizacji są szyfrowane frazą znaną tylko Tobie. Na kolejnych urządzeniach podaj tę samą frazę.</p>
    <label>Fraza<input name="passphrase" type="password" autocomplete="new-password" minlength="12" required></label>
    ${this.error_ ? html`<p role="alert">${this.error_}</p>` : ''}
    <button type="submit">Włącz synchronizację</button>
  </form>` : ''}
${this.step_ === 'working' ? html`
  <form><button disabled>Logowanie…</button></form>` : ''}
${this.step_ === 'done' ? html`
  <form>
    <h1>Zalogowano</h1>
    <p>Profil korzysta z konta <strong>${this.signedInEmail_}</strong>. Synchronizacja jest włączona.</p>
  </form>` : ''}
<!--_html_template_end_-->`;
  // clang-format on
}
