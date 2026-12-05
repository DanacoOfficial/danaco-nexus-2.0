// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/client/transport.ts
// Responsibility:   Implements transport.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Zdarzenie strumienia SSE. */
export interface StreamEvent {
  event: string;
  data: string;
  id?: string;
}

export interface StreamHandle {
  close(): void;
  /** Kończy się, gdy serwer zamknie strumień albo po `close()`; odrzucona przy błędzie odczytu. */
  closed: Promise<void>;
}

export interface SocketConnection {
  send(data: string): void;
  close(): void;
  onMessage(listener: (data: string) => void): void;
  onClose(listener: () => void): void;
}

/**
 * Interfejs opisuje warstwę sieciową wstrzykiwaną do klienta. W przeglądarce działa `createWebTransport`
 * (ciasteczko sesji BFF), a w powłoce natywnej adapter `net.fetch`, `net.stream` i `net.socket`
 * z tokenem po stronie warstwy natywnej.
 */
export interface Transport {
  fetch(appId: string, path: string, init: RequestInit): Promise<Response>;
  stream(appId: string, path: string, init: RequestInit, onEvent: (event: StreamEvent) => void): Promise<StreamHandle>;
  socket(appId: string, path: string): SocketConnection;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
