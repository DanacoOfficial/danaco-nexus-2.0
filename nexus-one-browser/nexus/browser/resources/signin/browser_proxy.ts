// Nexus One — most strony chrome://nexus-signin do przeglądarki (Mojo, ADR-0026). Strona nie ma dostępu do sieci:
// logowanie w Nexus Account wykonuje proces przeglądarki.

import {PageHandlerFactory, PageHandlerRemote} from './nexus_signin.mojom-webui.js';
import type {LoginResult, SigninState, StepResult} from './nexus_signin.mojom-webui.js';

export interface SigninBrowserProxy {
  getState(): Promise<SigninState>;
  login(identifier: string, password: string): Promise<LoginResult>;
  submitMfaCode(code: string): Promise<StepResult>;
  completeSignIn(syncPassphrase: string): Promise<StepResult>;
}

export class SigninBrowserProxyImpl implements SigninBrowserProxy {
  private readonly handler: PageHandlerRemote;

  constructor() {
    this.handler = new PageHandlerRemote();
    PageHandlerFactory.getRemote().createPageHandler(
        this.handler.$.bindNewPipeAndPassReceiver());
  }

  async getState(): Promise<SigninState> {
    return (await this.handler.getState()).state;
  }

  async login(identifier: string, password: string): Promise<LoginResult> {
    return (await this.handler.login(identifier, password)).result;
  }

  async submitMfaCode(code: string): Promise<StepResult> {
    return (await this.handler.submitMfaCode(code)).result;
  }

  async completeSignIn(syncPassphrase: string): Promise<StepResult> {
    return (await this.handler.completeSignIn(syncPassphrase)).result;
  }

  private static instance: SigninBrowserProxy|null = null;

  static getInstance(): SigninBrowserProxy {
    return SigninBrowserProxyImpl.instance ??= new SigninBrowserProxyImpl();
  }
}
