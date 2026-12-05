// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/assistant/browser_proxy.ts
// Responsibility:   Implements browser_proxy.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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

  // Metoda zwraca pytanie odłożone przez stronę nowej karty („Zapytaj Nexus”, ADR-0047).
  async takePendingPrompt(): Promise<string|null> {
    return (await this.handler.takePendingPrompt()).prompt ?? null;
  }

  // Tryb lokalny (ADR-0030) udostępnia modele i rozmowę z Ollamą na urządzeniu, bez konta Nexus.
  async getLocalModels(): Promise<{models: string[], error: string|null}> {
    return await this.handler.getLocalModels();
  }

  sendLocalMessage(
      model: string, history: ChatMessage[], content: string, task: Task,
      includePage: boolean, targetLanguage: string|null) {
    this.handler.sendLocalMessage(
        model, history, content, task, includePage, targetLanguage);
  }

  private static instance: AssistantBrowserProxy|null = null;

  static getInstance(): AssistantBrowserProxy {
    return AssistantBrowserProxy.instance ??= new AssistantBrowserProxy();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
