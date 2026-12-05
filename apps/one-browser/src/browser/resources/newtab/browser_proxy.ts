// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/newtab/browser_proxy.ts
// Responsibility:   Implements browser_proxy.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — most strony nowej karty do przeglądarki (Mojo, ADR-0034).

import {PageHandlerFactory, PageHandlerRemote} from './nexus_newtab.mojom-webui.js';
import type {City, Tile, Weather, Workspace} from './nexus_newtab.mojom-webui.js';

export class NewTabBrowserProxy {
  private readonly handler: PageHandlerRemote = new PageHandlerRemote();

  constructor() {
    PageHandlerFactory.getRemote().createPageHandler(
        this.handler.$.bindNewPipeAndPassReceiver());
  }

  async getTiles(): Promise<Tile[]> {
    return (await this.handler.getTiles()).tiles;
  }

  async getSearchEngineName(): Promise<string> {
    return (await this.handler.getSearchEngineName()).name;
  }

  async getProfileKind(): Promise<{kind: string, organization: string}> {
    return await this.handler.getProfileKind();
  }

  search(query: string) {
    this.handler.search(query);
  }

  // „Zapytaj Nexus”: pytanie trafia do panelu asystenta w tym oknie (ADR-0047).
  askAssistant(prompt: string) {
    this.handler.askAssistant(prompt);
  }

  async getWorkspace(): Promise<Workspace|null> {
    return (await this.handler.getWorkspace()).workspace ?? null;
  }

  openWorkspace(id: string) {
    this.handler.openWorkspace(id);
  }

  // Metoda zwraca pogodę z Open-Meteo pobieraną przez przeglądarkę (ADR-0048).
  async searchCities(query: string): Promise<City[]> {
    return (await this.handler.searchCities(query)).cities;
  }

  async getWeather(latitude: number, longitude: number): Promise<Weather|null> {
    return (await this.handler.getWeather(latitude, longitude)).weather ?? null;
  }

  private static instance: NewTabBrowserProxy|null = null;

  static getInstance(): NewTabBrowserProxy {
    return NewTabBrowserProxy.instance ??= new NewTabBrowserProxy();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
