// Nexus One — most strony nowej karty do przeglądarki (Mojo, ADR-0034).

import {PageHandlerFactory, PageHandlerRemote} from './nexus_newtab.mojom-webui.js';
import type {Tile} from './nexus_newtab.mojom-webui.js';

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

  search(query: string) {
    this.handler.search(query);
  }

  private static instance: NewTabBrowserProxy|null = null;

  static getInstance(): NewTabBrowserProxy {
    return NewTabBrowserProxy.instance ??= new NewTabBrowserProxy();
  }
}
