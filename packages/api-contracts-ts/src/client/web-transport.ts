// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/client/web-transport.ts
// Responsibility:   Implements web-transport.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ApiError, type ProblemDocument } from "./client.js";
import { SseParser } from "./sse.js";
import type { SocketConnection, StreamEvent, StreamHandle, Transport } from "./transport.js";

const CSRF_HEADER = "X-Nexus-Request";

export interface WebTransportOptions {
  /** Funkcja zwraca adres bazowy BFF aplikacji, na przykład `https://mail.danaco-nexus.pl`, bez końcowego ukośnika. */
  baseUrl: (appId: string) => string;
  fetchImplementation?: typeof fetch;
  createSocket?: (url: string) => WebSocket;
}

function withCredentials(init: RequestInit, signal?: AbortSignal): RequestInit {
  const headers = new Headers(init.headers);
  headers.set(CSRF_HEADER, "1");
  const request: RequestInit = { ...init, headers, credentials: "include" };
  if (signal !== undefined) request.signal = signal;
  return request;
}

async function readEvents(body: ReadableStream<Uint8Array>, onEvent: (event: StreamEvent) => void): Promise<void> {
  const parser = new SseParser();
  const decoder = new TextDecoder();
  const reader = body.getReader();
  for (let part = await reader.read(); !part.done; part = await reader.read()) {
    parser.push(decoder.decode(part.value, { stream: true })).forEach(onEvent);
  }
}

function socketConnection(socket: WebSocket): SocketConnection {
  return {
    send: (data) => socket.send(data),
    close: () => socket.close(),
    onMessage: (listener) => socket.addEventListener("message", (event) => listener(String(event.data))),
    onClose: (listener) => socket.addEventListener("close", () => listener()),
  };
}

/** Funkcja tworzy transport przeglądarkowy: żądania do BFF aplikacji z ciasteczkiem sesji i nagłówkiem CSRF. */
export function createWebTransport(options: WebTransportOptions): Transport {
  const send = options.fetchImplementation ?? ((...args) => globalThis.fetch(...args));
  const createSocket = options.createSocket ?? ((url: string) => new WebSocket(url));
  const url = (appId: string, path: string): string => `${options.baseUrl(appId)}${path}`;

  return {
    fetch: (appId, path, init) => send(url(appId, path), withCredentials(init)),

    async stream(appId, path, init, onEvent): Promise<StreamHandle> {
      const controller = new AbortController();
      init.signal?.addEventListener("abort", () => controller.abort());
      const response = await send(url(appId, path), withCredentials(init, controller.signal));
      if (!response.ok || response.body === null) {
        const problem = (await response.json().catch(() => null)) as ProblemDocument | null;
        throw new ApiError(response.status, problem);
      }
      const closed = readEvents(response.body, onEvent).catch((error: unknown) => {
        if (!controller.signal.aborted) throw error;
      });
      return { close: () => controller.abort(), closed };
    },

    socket: (appId, path) => socketConnection(createSocket(url(appId, path).replace(/^http/, "ws"))),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
