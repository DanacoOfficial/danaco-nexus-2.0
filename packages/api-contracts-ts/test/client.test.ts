// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/client.test.ts
// Responsibility:   Implements client.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import {
  ApiError,
  createClient,
  createWebTransport,
  ForbiddenTargetError,
  SseParser,
  type StreamEvent,
  type Transport,
} from "../src/client/index.js";

const PROBLEM = {
  type: "https://danaco-nexus.pl/problemy/premium-required",
  title: "Ta funkcja wymaga wyższego planu",
  status: 402,
  detail: "Ta funkcja wymaga wyższego planu.",
  instance: "/api/mail/v1/report",
  request_id: "11111111-1111-4111-8111-111111111111",
  reason: "plan_without_ai",
};

interface Call {
  appId: string;
  path: string;
  init: RequestInit;
}

function recordingTransport(respond: () => Response): { transport: Transport; calls: Call[] } {
  const calls: Call[] = [];
  const unused = (): never => {
    throw new Error("nieużywane w tym teście");
  };
  const transport: Transport = {
    fetch: async (appId, path, init) => {
      calls.push({ appId, path, init });
      return respond();
    },
    stream: unused,
    socket: unused,
  };
  return { transport, calls };
}

const json = (body: unknown, init: ResponseInit = {}) =>
  new Response(JSON.stringify(body), { headers: { "Content-Type": "application/json" }, ...init });

describe("createClient.request", () => {
  it("wysyła JSON przez wstrzyknięty transport i zwraca odpowiedź", async () => {
    const { transport, calls } = recordingTransport(() => json({ id: "m1" }));
    const client = createClient({ appId: "mail", transport });
    const result = await client.request<{ id: string }>("POST", "/api/mail/v1/messages", {
      body: { subject: "Temat" },
      idempotencyKey: "klucz-1",
    });
    expect(result).toEqual({ id: "m1" });
    const call = calls[0] as Call;
    expect([call.appId, call.path, call.init.method, call.init.body]).toEqual([
      "mail",
      "/api/mail/v1/messages",
      "POST",
      '{"subject":"Temat"}',
    ]);
    const headers = call.init.headers as Record<string, string>;
    expect(headers["Idempotency-Key"]).toBe("klucz-1");
    expect(headers["Content-Type"]).toBe("application/json");
    expect(headers["X-Request-Id"]).toMatch(/^[0-9a-f-]{36}$/);
  });

  it("odpowiedź 204 daje undefined", async () => {
    const { transport } = recordingTransport(() => new Response(null, { status: 204 }));
    const client = createClient({ appId: "mail", transport });
    expect(await client.request("DELETE", "/api/mail/v1/messages/m1")).toBeUndefined();
  });

  it("odpowiedź problem+json staje się ApiError z kodem typu", async () => {
    const { transport } = recordingTransport(
      () => new Response(JSON.stringify(PROBLEM), { status: 402, headers: { "Content-Type": "application/problem+json" } }),
    );
    const client = createClient({ appId: "mail", transport });
    const error = await client.request("GET", "/api/mail/v1/report").catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError);
    expect([(error as ApiError).status, (error as ApiError).code]).toEqual([402, "premium-required"]);
    expect((error as ApiError).problem?.["reason"]).toBe("plan_without_ai");
  });

  it("błąd bez problem+json zachowuje status", async () => {
    const { transport } = recordingTransport(() => new Response("<html>", { status: 502 }));
    const error = await createClient({ appId: "mail", transport })
      .request("GET", "/api/mail/v1/messages")
      .catch((reason: unknown) => reason);
    expect([(error as ApiError).status, (error as ApiError).problem, (error as ApiError).code]).toEqual([502, null, null]);
  });

  it.each(["/api/cloud/v1/files", "/api/mail/v2/messages", "https://obcy.example/api/mail/v1/x", "/api/mail/v1/../../x"])(
    "odmawia ścieżki spoza prefiksu aplikacji: %s",
    async (path) => {
      const { transport, calls } = recordingTransport(() => json({}));
      const client = createClient({ appId: "mail", transport });
      await expect(client.request("GET", path)).rejects.toBeInstanceOf(ForbiddenTargetError);
      expect(calls).toHaveLength(0);
    },
  );
});

describe("SseParser", () => {
  it("składa zdarzenia z fragmentów i pomija komentarze", () => {
    const parser = new SseParser();
    const events = [
      ...parser.push(": ping\nevent: message.created\nda"),
      ...parser.push("ta: {\"id\":1}\n\nid: 7\r\ndata: a\r\ndata: b\r\n\r\n"),
    ];
    expect(events).toEqual([
      { event: "message.created", data: '{"id":1}' },
      { event: "message", data: "a\nb", id: "7" },
    ]);
  });

  it("nie wysyła zdarzenia bez pola data", () => {
    expect(new SseParser().push("event: x\n\n")).toEqual([]);
  });
});

describe("createWebTransport", () => {
  const baseUrl = (appId: string) => `https://${appId}.danaco-nexus.pl`;

  it("dodaje ciasteczko i znacznik CSRF do żądania", async () => {
    const seen: { url: string; init: RequestInit }[] = [];
    const transport = createWebTransport({
      baseUrl,
      fetchImplementation: async (url, init) => {
        seen.push({ url: String(url), init: init ?? {} });
        return json({});
      },
    });
    await transport.fetch("mail", "/api/mail/v1/messages", { method: "GET", headers: { Accept: "application/json" } });
    const request = seen[0] as { url: string; init: RequestInit };
    expect(request.url).toBe("https://mail.danaco-nexus.pl/api/mail/v1/messages");
    expect(request.init.credentials).toBe("include");
    expect(new Headers(request.init.headers).get("X-Nexus-Request")).toBe("1");
    expect(new Headers(request.init.headers).get("Accept")).toBe("application/json");
  });

  it("czyta strumień SSE i kończy po jego zamknięciu", async () => {
    const encoder = new TextEncoder();
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(encoder.encode("event: tick\ndata: 1\n\nevent: ti"));
        controller.enqueue(encoder.encode("ck\ndata: 2\n\n"));
        controller.close();
      },
    });
    const transport = createWebTransport({
      baseUrl,
      fetchImplementation: async () => new Response(body, { headers: { "Content-Type": "text/event-stream" } }),
    });
    const received: StreamEvent[] = [];
    const handle = await createClient({ appId: "mail", transport }).stream("/api/mail/v1/events", (e) => received.push(e));
    await handle.closed;
    expect(received.map((e) => e.data)).toEqual(["1", "2"]);
  });

  it("odrzuca strumień z błędem HTTP jako ApiError", async () => {
    const transport = createWebTransport({
      baseUrl,
      fetchImplementation: async () =>
        new Response(JSON.stringify(PROBLEM), { status: 402, headers: { "Content-Type": "application/problem+json" } }),
    });
    await expect(
      createClient({ appId: "mail", transport }).stream("/api/mail/v1/events", () => undefined),
    ).rejects.toMatchObject({ status: 402, code: "premium-required" });
  });

  it("otwiera gniazdo pod adresem ws z prefiksem aplikacji", () => {
    const urls: string[] = [];
    const listeners = new Map<string, (event: { data?: unknown }) => void>();
    const fakeSocket = {
      send: () => undefined,
      close: () => undefined,
      addEventListener: (type: string, listener: (event: { data?: unknown }) => void) => listeners.set(type, listener),
    } as unknown as WebSocket;
    const transport = createWebTransport({
      baseUrl,
      createSocket: (url) => {
        urls.push(url);
        return fakeSocket;
      },
    });
    const messages: string[] = [];
    const connection = createClient({ appId: "mail", transport }).socket("/api/mail/v1/live");
    connection.onMessage((data) => messages.push(data));
    listeners.get("message")?.({ data: "witaj" });
    expect(urls).toEqual(["wss://mail.danaco-nexus.pl/api/mail/v1/live"]);
    expect(messages).toEqual(["witaj"]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
