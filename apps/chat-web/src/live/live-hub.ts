// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/live/live-hub.ts
// Responsibility:   Implements live-hub.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ChatClient, type ConnectionState } from "../protocol/index.ts";
import type { ClientFrame, ServerFrame } from "../protocol/frames.ts";
import type { SocketLike } from "../protocol/client.ts";

/** Typ opisuje odbiorcę ramek serwera. */
export type FrameListener = (frame: ServerFrame) => void;

/** Interfejs opisuje stan połączenia widoczny w interfejsie. */
export interface LiveStatus {
  state: ConnectionState;
  closeCode: number | undefined;
  /** Pole mówi, że broker zgubił zdarzenia i widoki muszą odczytać dane przez REST. */
  resyncRequired: boolean;
}

/** Interfejs opisuje opcje połączenia na żywo. */
export interface LiveHubOptions {
  url: string;
  client: { name: string; version: string };
  createSocket?: (url: string) => SocketLike;
}

/** Klasa trzyma jedno połączenie z brokerem i rozsyła ramki do subskrybentów widoków. */
export class LiveHub {
  readonly #client: ChatClient;
  readonly #listeners = new Set<FrameListener>();
  readonly #statusListeners = new Set<(status: LiveStatus) => void>();
  #status: LiveStatus = { state: "closed", closeCode: undefined, resyncRequired: false };

  constructor(options: LiveHubOptions) {
    const clientOptions = {
      url: options.url,
      client: options.client,
      ...(options.createSocket === undefined ? {} : { createSocket: options.createSocket }),
    };
    this.#client = new ChatClient(clientOptions, {
      onFrame: (frame) => this.#dispatch(frame),
      onState: (state, closeCode) => this.#setStatus({ ...this.#status, state, closeCode }),
    });
  }

  get status(): LiveStatus {
    return this.#status;
  }

  start(): void {
    this.#client.connect();
  }

  stop(): void {
    this.#client.close();
  }

  /** Metoda wysyła ramkę, gdy połączenie jest gotowe; w przeciwnym razie ją pomija i zwraca `false`. */
  trySend(frame: ClientFrame): boolean {
    if (this.#status.state !== "open") return false;
    this.#client.send(frame);
    return true;
  }

  subscribe(listener: FrameListener): () => void {
    this.#listeners.add(listener);
    return () => this.#listeners.delete(listener);
  }

  watch(listener: (status: LiveStatus) => void): () => void {
    this.#statusListeners.add(listener);
    return () => this.#statusListeners.delete(listener);
  }

  /** Metoda potwierdza, że widoki odczytały dane po `resync_required`. */
  resynced(): void {
    if (this.#status.resyncRequired) this.#setStatus({ ...this.#status, resyncRequired: false });
  }

  #dispatch(frame: ServerFrame): void {
    if (frame.type === "resync_required" || (frame.type === "ready" && !frame.data.session_resumed)) {
      this.#setStatus({ ...this.#status, resyncRequired: true });
    }
    for (const listener of this.#listeners) listener(frame);
  }

  #setStatus(status: LiveStatus): void {
    this.#status = status;
    for (const listener of this.#statusListeners) listener(status);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
