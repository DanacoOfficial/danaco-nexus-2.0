// Nexus One — most strony chrome://nexus-signin do przeglądarki (Mojo, ADR-0026). Strona nie ma dostępu do sieci:
// autoryzację w Nexusie (OIDC, ADR-0050) i zasilenie konta wykonuje proces przeglądarki.

import {PageCallbackRouter, PageHandlerFactory, PageHandlerRemote} from './nexus_signin.mojom-webui.js';
import type {SigninState, StepResult} from './nexus_signin.mojom-webui.js';

export interface SigninBrowserProxy {
  readonly callbackRouter: PageCallbackRouter;
  getState(): Promise<SigninState>;
  startSignIn(): void;
  completeSignIn(syncPassphrase: string): Promise<StepResult>;
}

export class SigninBrowserProxyImpl implements SigninBrowserProxy {
  readonly callbackRouter: PageCallbackRouter = new PageCallbackRouter();
  private readonly handler: PageHandlerRemote;

  constructor() {
    this.handler = new PageHandlerRemote();
    PageHandlerFactory.getRemote().createPageHandler(
        this.callbackRouter.$.bindNewPipeAndPassRemote(),
        this.handler.$.bindNewPipeAndPassReceiver());
  }

  async getState(): Promise<SigninState> {
    return (await this.handler.getState()).state;
  }

  startSignIn() {
    this.handler.startSignIn();
  }

  async completeSignIn(syncPassphrase: string): Promise<StepResult> {
    return (await this.handler.completeSignIn(syncPassphrase)).result;
  }

  private static instance: SigninBrowserProxy|null = null;

  static getInstance(): SigninBrowserProxy {
    return SigninBrowserProxyImpl.instance ??= new SigninBrowserProxyImpl();
  }
}
