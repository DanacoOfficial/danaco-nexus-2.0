// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/protocol/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ProtocolError, decodeFrame, encodeFrame } from "./codec.ts";
import { PROTOCOL_VERSION, type ClientFrame, type HelloFrame, type ServerFrame } from "./frames.ts";
import { SESSION_REJECTED_CLOSE_CODES, reconnectDelay } from "./reconnect.ts";

const NORMAL_CLOSURE = 1000;
const MS_PER_SECOND = 1000;
const PING_FRAME: ClientFrame = { v: PROTOCOL_VERSION, type: "ping", data: {} };

export type ConnectionState = "connecting" | "open" | "closed";

export interface SocketLike {
  onopen: ((event: Event) => void) | null;
  onmessage: ((event: MessageEvent) => void) | null;
  onclose: ((event: CloseEvent) => void) | null;
  send(data: string): void;
  close(code?: number): void;
}

export interface ChatClientOptions {
  url: string;
  client: { name: string; version: string };
  /** Token tylko dla klientów natywnych; przeglądarka uwierzytelnia się ciasteczkiem sesji. */
  token?: string;
  createSocket?: (url: string) => SocketLike;
  random?: () => number;
}

export interface ChatClientHandlers {
  onFrame(frame: ServerFrame): void;
  /** `closeCode` towarzyszy stanowi `closed`; kody 4401 i 4403 kończą próby połączenia. */
  onState?(state: ConnectionState, closeCode?: number): void;
  onProtocolError?(error: ProtocolError): void;
}

export class ChatClient {
  readonly #options: ChatClientOptions;
  readonly #handlers: ChatClientHandlers;
  #socket: SocketLike | null = null;
  #lastStreamId: string | undefined;
  #attempt = 0;
  #stopped = true;
  #heartbeat: ReturnType<typeof setInterval> | undefined;
  #retry: ReturnType<typeof setTimeout> | undefined;
  #state: ConnectionState = "closed";

  constructor(options: ChatClientOptions, handlers: ChatClientHandlers) {
    this.#options = options;
    this.#handlers = handlers;
  }

  connect(): void {
    this.#stopped = false;
    if (this.#socket !== null) {
      return;
    }
    clearTimeout(this.#retry);
    const socket = (this.#options.createSocket ?? ((url) => new WebSocket(url)))(this.#options.url);
    socket.onopen = () => this.#transmit(this.#hello());
    socket.onmessage = (event) => this.#receive(event.data);
    socket.onclose = (event) => this.#closed(event.code);
    this.#socket = socket;
    this.#setState("connecting");
  }

  send(frame: ClientFrame): void {
    if (this.#state !== "open") {
      throw new ProtocolError("Połączenie nie jest jeszcze gotowe.");
    }
    this.#transmit(frame);
  }

  close(): void {
    this.#stopped = true;
    clearTimeout(this.#retry);
    this.#socket?.close(NORMAL_CLOSURE);
  }

  #hello(): HelloFrame {
    const data: HelloFrame["data"] = { client: this.#options.client };
    if (this.#lastStreamId !== undefined) {
      data.resume_from = this.#lastStreamId;
    }
    if (this.#options.token !== undefined) {
      data.token = this.#options.token;
    }
    return { v: PROTOCOL_VERSION, type: "hello", data };
  }

  #transmit(frame: ClientFrame): void {
    this.#socket?.send(encodeFrame(frame));
  }

  #receive(raw: unknown): void {
    let frame: ServerFrame;
    try {
      frame = decodeFrame(typeof raw === "string" ? raw : "");
    } catch (error) {
      if (error instanceof ProtocolError) {
        this.#handlers.onProtocolError?.(error);
        return;
      }
      throw error;
    }
    this.#track(frame);
    this.#handlers.onFrame(frame);
  }

  #track(frame: ServerFrame): void {
    if (frame.type === "ready") {
      this.#attempt = 0;
      this.#startHeartbeat(frame.data.heartbeat_s);
      this.#setState("open");
    } else if (frame.type === "event") {
      this.#lastStreamId = frame.data.stream_id;
    } else if (frame.type === "resync_required") {
      this.#lastStreamId = undefined;
    }
  }

  #startHeartbeat(seconds: number): void {
    clearInterval(this.#heartbeat);
    this.#heartbeat = setInterval(() => this.#transmit(PING_FRAME), seconds * MS_PER_SECOND);
  }

  #closed(code: number): void {
    clearInterval(this.#heartbeat);
    this.#socket = null;
    this.#setState("closed", code);
    if (this.#stopped || SESSION_REJECTED_CLOSE_CODES.has(code)) {
      return;
    }
    const random = this.#options.random ?? Math.random;
    this.#retry = setTimeout(() => this.connect(), reconnectDelay(code, this.#attempt++, random));
  }

  #setState(state: ConnectionState, closeCode?: number): void {
    this.#state = state;
    this.#handlers.onState?.(state, closeCode);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
