// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/signin/signin_app.ts
// Responsibility:   Implements signin_app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — strona chrome://nexus-signin: logowanie kontem Danaco Nexus na stronie Nexusa (OIDC + PKCE,
// ADR-0050) i włączenie synchronizacji z frazą (ADR-0014, ADR-0023). Strona otwiera autoryzację w nowej karcie,
// czeka na wynik od przeglądarki i prosi o frazę synchronizacji.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {SigninBrowserProxyImpl} from './browser_proxy.js';
import type {SigninBrowserProxy} from './browser_proxy.js';
import {getCss} from './signin_app.css.js';
import {getHtml} from './signin_app.html.js';

export type Step = 'loading'|'start'|'waiting'|'passphrase'|'working'|'done';

// Słownik mapuje kod błędu z przeglądarki na klucz napisu (loadTimeData).
const MESSAGES: Record<string, string> = {
  access_denied: 'errorAccessDenied',
  authorization_failed: 'errorVerification',
  state_mismatch: 'errorVerification',
  issuer_mismatch: 'errorVerification',
  invalid_id_token: 'errorVerification',
  invalid_response: 'errorVerification',
  invalid_grant: 'errorVerification',
  authorization_expired: 'errorExpired',
  no_email: 'errorNoEmail',
  not_logged_in: 'errorNotAuthorized',
  temporarily_unavailable: 'errorRateLimited',
  network: 'errorNetwork',
  already_signed_in: 'errorAlreadySignedIn',
  primary_account_rejected: 'errorAccountRejected',
  passphrase_too_short: 'errorPassphraseTooShort',
};

const NexusSigninAppElementBase = I18nMixinLit(CrLitElement);

export class NexusSigninAppElement extends NexusSigninAppElementBase {
  static get is() {
    return 'nexus-signin-app';
  }

  static override get styles() {
    return getCss();
  }

  override render() {
    return getHtml.bind(this)();
  }

  static override get properties() {
    return {
      step_: {type: String},
      error_: {type: String},
      email_: {type: String},
    };
  }

  protected accessor step_: Step = 'loading';
  protected accessor error_: string = '';
  // Pole zawiera konto po autoryzacji (krok frazy) albo konto zalogowane (krok końcowy).
  protected accessor email_: string = '';
  private readonly proxy_: SigninBrowserProxy =
      SigninBrowserProxyImpl.getInstance();

  override async connectedCallback() {
    super.connectedCallback();
    const router = this.proxy_.callbackRouter;
    router.onAuthorized.addListener((email: string) => {
      this.error_ = '';
      this.email_ = email;
      this.step_ = 'passphrase';
    });
    router.onAuthorizationFailed.addListener((code: string) => {
      this.error_ = this.message_(code);
      this.step_ = 'start';
    });
    const state = await this.proxy_.getState();
    if (state.signedInEmail) {
      this.email_ = state.signedInEmail;
      this.step_ = 'done';
    } else if (state.authorizedEmail) {
      this.email_ = state.authorizedEmail;
      this.step_ = 'passphrase';
    } else {
      this.step_ = 'start';
    }
  }

  private message_(code: string): string {
    const key = MESSAGES[code];
    return key ? this.i18n(key) : this.i18n('errorGeneric', code);
  }

  protected onStartClick_() {
    this.error_ = '';
    this.step_ = 'waiting';
    this.proxy_.startSignIn();
  }

  protected onPassphraseSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const passphrase =
        (form.elements.namedItem('passphrase') as HTMLInputElement).value;
    if (passphrase.length < 12) {
      this.error_ = this.message_('passphrase_too_short');
      return;
    }
    this.error_ = '';
    this.step_ = 'working';
    void this.proxy_.completeSignIn(passphrase).then(async (result) => {
      if (!result.success) {
        this.error_ = this.message_(result.error ?? 'error');
        this.step_ = result.error === 'not_logged_in' ? 'start' : 'passphrase';
        return;
      }
      const state = await this.proxy_.getState();
      this.email_ = state.signedInEmail ?? this.email_;
      this.step_ = 'done';
    });
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-signin-app': NexusSigninAppElement;
  }
}

customElements.define(NexusSigninAppElement.is, NexusSigninAppElement);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
