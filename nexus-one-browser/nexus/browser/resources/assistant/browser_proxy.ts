// Nexus One — most panelu asystenta do przeglądarki (Mojo, ADR-0028). Panel nie ma dostępu do sieci ani tokenów.

import {PageCallbackRouter, PageHandlerFactory, PageHandlerRemote} from './nexus_assistant.mojom-webui.js';
import type {ChatMessage, Conversation, PanelState, Task} from './nexus_assistant.mojom-webui.js';

export class AssistantBrowserProxy {
  readonly callbackRouter: PageCallbackRouter = new PageCallbackRouter();
  private readonly handler: PageHandlerRemote = new PageHandlerRemote();

  constructor() {
    PageHandlerFactory.getRemote().createPageHandler(
        this.callbackRouter.$.bindNewPipeAndPassRemote(),
        this.handler.$.bindNewPipeAndPassReceiver());
  }

  showUi() {
    this.handler.showUI();
  }

  async getState(): Promise<PanelState> {
    return (await this.handler.getState()).state;
  }

  async openConversation(id: string):
      Promise<{messages: ChatMessage[], error: string|null}> {
    return await this.handler.openConversation(id);
  }

  async newConversation(model: string|null):
      Promise<{conversation: Conversation|null, error: string|null}> {
    return await this.handler.newConversation(model);
  }

  sendMessage(
      conversationId: string, content: string, task: Task,
      includePage: boolean, targetLanguage: string|null) {
    this.handler.sendMessage(
        conversationId, content, task, includePage, targetLanguage);
  }

  cancelMessage() {
    this.handler.cancelMessage();
  }

  openSignIn() {
    this.handler.openSignIn();
  }

  private static instance: AssistantBrowserProxy|null = null;

  static getInstance(): AssistantBrowserProxy {
    return AssistantBrowserProxy.instance ??= new AssistantBrowserProxy();
  }
}
