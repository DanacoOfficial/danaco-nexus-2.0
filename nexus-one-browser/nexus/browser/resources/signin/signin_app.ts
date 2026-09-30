// Nexus One — strona chrome://nexus-signin: logowanie kontem Nexus i włączenie synchronizacji (ADR-0023,
// ADR-0026). Strona zbiera dane formularza; logowanie w Nexus Account wykonuje proces przeglądarki.

import {I18nMixinLit} from '//resources/cr_elements/i18n_mixin_lit.js';
import {CrLitElement} from '//resources/lit/v3_0/lit.rollup.js';

import {SigninBrowserProxyImpl} from './browser_proxy.js';
import type {SigninBrowserProxy} from './browser_proxy.js';
import {getCss} from './signin_app.css.js';
import {getHtml} from './signin_app.html.js';

export type Step = 'loading'|'credentials'|'mfa'|'passphrase'|'working'|'done';

// Kod błędu z przeglądarki → klucz napisu (loadTimeData).
const MESSAGES: Record<string, string> = {
  invalid_credentials: 'errorInvalidCredentials',
  email_not_verified: 'errorEmailNotVerified',
  invalid_mfa_code: 'errorInvalidCode',
  mfa_challenge_expired: 'errorCodeExpired',
  rate_limited: 'errorRateLimited',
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
      signedInEmail_: {type: String},
    };
  }

  protected accessor step_: Step = 'loading';
  protected accessor error_: string = '';
  protected accessor signedInEmail_: string = '';
  protected mfaMethods_: string[] = [];
  private readonly proxy_: SigninBrowserProxy =
      SigninBrowserProxyImpl.getInstance();

  override async connectedCallback() {
    super.connectedCallback();
    const state = await this.proxy_.getState();
    if (state.signedInEmail) {
      this.signedInEmail_ = state.signedInEmail;
      this.step_ = 'done';
    } else {
      this.step_ = 'credentials';
    }
  }

  private message_(code: string): string {
    const key = MESSAGES[code];
    return key ? this.i18n(key) : this.i18n('errorGeneric', code);
  }

  protected mfaHint_(): string {
    return this.mfaMethods_.includes('totp') ? this.i18n('mfaHintTotp') :
                                               this.i18n('mfaHintBackup');
  }

  private field_(form: HTMLFormElement, name: string): string {
    return (form.elements.namedItem(name) as HTMLInputElement).value;
  }

  // Wykonuje krok; przy błędzie wraca do `back` z komunikatem dla kodu błędu.
  private async run_(
      action: () => Promise<{error: string|null}|null>, back: Step) {
    this.error_ = '';
    this.step_ = 'working';
    const failure = await action();
    if (failure !== null) {
      this.error_ = this.message_(failure.error ?? 'error');
      this.step_ = back;
    }
  }

  protected onCredentialsSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    void this.run_(async () => {
      const result = await this.proxy_.login(
          this.field_(form, 'email'), this.field_(form, 'password'));
      if (!result.success) {
        return result;
      }
      if (result.mfaRequired) {
        this.mfaMethods_ = result.mfaMethods;
        this.step_ = 'mfa';
      } else {
        this.step_ = 'passphrase';
      }
      return null;
    }, 'credentials');
  }

  protected onMfaSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    void this.run_(async () => {
      const result =
          await this.proxy_.submitMfaCode(this.field_(form, 'code').trim());
      if (!result.success) {
        return result;
      }
      this.step_ = 'passphrase';
      return null;
    }, 'mfa');
  }

  protected onPassphraseSubmit_(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const passphrase = this.field_(form, 'passphrase');
    if (passphrase.length < 12) {
      this.error_ = this.message_('passphrase_too_short');
      return;
    }
    void this.run_(async () => {
      const result = await this.proxy_.completeSignIn(passphrase);
      if (!result.success) {
        return result;
      }
      const state = await this.proxy_.getState();
      this.signedInEmail_ = state.signedInEmail ?? '';
      this.step_ = 'done';
      return null;
    }, 'passphrase');
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nexus-signin-app': NexusSigninAppElement;
  }
}

customElements.define(NexusSigninAppElement.is, NexusSigninAppElement);
