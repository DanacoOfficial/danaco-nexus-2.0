// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/protocol/client.test.ts
// Responsibility:   Implements client.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ChatClient,
  ProtocolError,
  type ChatClientHandlers,
  type ConnectionState,
  type ServerFrame,
  type SocketLike,
} from "../../src/protocol/index.ts";

class FakeSocket implements SocketLike {
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  sent: Record<string, unknown>[] = [];
  closedWith: number | undefined;

  send(data: string): void {
    this.sent.push(JSON.parse(data) as Record<string, unknown>);
  }

  close(code?: number): void {
    this.closedWith = code;
  }

  open(): void {
    this.onopen?.(new Event("open"));
  }

  receive(data: unknown): void {
    const body = typeof data === "string" || data instanceof ArrayBuffer ? data : JSON.stringify(data);
    this.onmessage?.(new MessageEvent("message", { data: body }));
  }

  drop(code: number): void {
    this.onclose?.(new CloseEvent("close", { code }));
  }
}

const ready = { v: 1, type: "ready", data: { connection_id: "c1", session_resumed: false, heartbeat_s: 25 } };
const event = (streamId: string) => ({
  v: 1,
  type: "event",
  data: { stream_id: streamId, kind: "message.sent", conversation_id: "c", seq: 1, payload: {} },
});

let sockets: FakeSocket[];
let frames: ServerFrame[];
let states: [ConnectionState, number | undefined][];
let errors: ProtocolError[];

function newClient(token?: string): ChatClient {
  const handlers: ChatClientHandlers = {
    onFrame: (frame) => frames.push(frame),
    onState: (state, code) => states.push([state, code]),
    onProtocolError: (error) => errors.push(error),
  };
  return new ChatClient(
    {
      url: "wss://chat.example/ws",
      client: { name: "test", version: "1" },
      ...(token === undefined ? {} : { token }),
      createSocket: () => {
        const socket = new FakeSocket();
        sockets.push(socket);
        return socket;
      },
      random: () => 0,
    },
    handlers,
  );
}

function openAndReady(client: ChatClient): FakeSocket {
  client.connect();
  const socket = sockets.at(-1) as FakeSocket;
  socket.open();
  socket.receive(ready);
  return socket;
}

beforeEach(() => {
  vi.useFakeTimers();
  sockets = [];
  frames = [];
  states = [];
  errors = [];
});

afterEach(() => {
  vi.useRealTimers();
});

describe("ChatClient", () => {
  it("wysyła hello jako pierwszą ramkę i przechodzi w stan open po ready", () => {
    const socket = openAndReady(newClient("tok"));
    expect(socket.sent[0]).toEqual({ v: 1, type: "hello", data: { client: { name: "test", version: "1" }, token: "tok" } });
    expect(states).toEqual([["connecting", undefined], ["open", undefined]]);
    expect(frames).toHaveLength(1);
  });

  it("nie otwiera drugiego gniazda przy ponownym connect", () => {
    const client = newClient();
    client.connect();
    client.connect();
    expect(sockets).toHaveLength(1);
  });

  it("odmawia wysyłania, zanim połączenie jest gotowe", () => {
    const client = newClient();
    client.connect();
    expect(() => client.send({ v: 1, type: "ping", data: {} })).toThrow(ProtocolError);
  });

  it("wysyła ramki po ready i pinguje co heartbeat_s", () => {
    const client = newClient();
    const socket = openAndReady(client);
    client.send({ v: 1, type: "read", data: { conversation_id: "c", seq: 4 } });
    vi.advanceTimersByTime(25_000);
    expect(socket.sent.map((frame) => frame["type"])).toEqual(["hello", "read", "ping"]);
  });

  it("wznawia od ostatniego strumienia po zerwaniu połączenia", () => {
    const client = newClient();
    const first = openAndReady(client);
    first.receive(event("s-7"));
    first.drop(1006);
    vi.advanceTimersByTime(1000);
    const second = sockets[1] as FakeSocket;
    second.open();
    expect(second.sent[0]).toMatchObject({ data: { resume_from: "s-7" } });
  });

  it("po resync_required zaczyna od nowa bez resume_from", () => {
    const client = newClient();
    const first = openAndReady(client);
    first.receive(event("s-7"));
    first.receive({ v: 1, type: "resync_required", data: { reason: "stream_lost" } });
    first.drop(1012);
    vi.advanceTimersByTime(0);
    const second = sockets[1] as FakeSocket;
    second.open();
    expect(second.sent[0]?.["data"]).not.toHaveProperty("resume_from");
  });

  it.each([4401, 4403])("nie łączy się ponownie po kodzie %i", (code) => {
    const socket = openAndReady(newClient());
    socket.drop(code);
    vi.advanceTimersByTime(60_000);
    expect(sockets).toHaveLength(1);
    expect(states.at(-1)).toEqual(["closed", code]);
  });

  it("zatrzymuje ping po zamknięciu połączenia", () => {
    const socket = openAndReady(newClient());
    socket.drop(4401);
    vi.advanceTimersByTime(60_000);
    expect(socket.sent).toHaveLength(1);
  });

  it("close kończy połączenie kodem 1000 i wyłącza ponowne łączenie", () => {
    const client = newClient();
    const socket = openAndReady(client);
    client.close();
    socket.drop(1000);
    vi.advanceTimersByTime(60_000);
    expect(socket.closedWith).toBe(1000);
    expect(sockets).toHaveLength(1);
  });

  it("close przed połączeniem niczego nie robi", () => {
    expect(() => newClient().close()).not.toThrow();
  });

  it("zgłasza ramkę niezgodną z protokołem i nie przekazuje jej dalej", () => {
    const socket = openAndReady(newClient());
    socket.receive("nie json");
    socket.receive(new ArrayBuffer(2));
    expect(errors).toHaveLength(2);
    expect(frames).toHaveLength(1);
  });

  it("ignoruje błąd protokołu, gdy nie ma obsługi", () => {
    const client = new ChatClient(
      { url: "wss://x", client: { name: "t", version: "1" }, createSocket: () => sockets[sockets.push(new FakeSocket()) - 1] as FakeSocket },
      { onFrame: (frame) => frames.push(frame) },
    );
    client.connect();
    expect(() => sockets[0]?.receive("{")).not.toThrow();
  });

  it("używa globalnego WebSocket, gdy nie podano fabryki gniazd", () => {
    const created: string[] = [];
    vi.stubGlobal("WebSocket", class extends FakeSocket { constructor(url: string) { super(); created.push(url); } });
    new ChatClient({ url: "wss://domyslny", client: { name: "t", version: "1" } }, { onFrame: () => undefined }).connect();
    vi.unstubAllGlobals();
    expect(created).toEqual(["wss://domyslny"]);
  });

  it("używa Math.random, gdy nie podano generatora", () => {
    const client = new ChatClient(
      { url: "wss://x", client: { name: "t", version: "1" }, createSocket: () => sockets[sockets.push(new FakeSocket()) - 1] as FakeSocket },
      { onFrame: () => undefined },
    );
    client.connect();
    sockets[0]?.drop(1012);
    vi.advanceTimersByTime(2000);
    expect(sockets).toHaveLength(2);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
