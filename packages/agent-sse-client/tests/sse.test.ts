// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/agent-sse-client/tests/sse.test.ts
// Responsibility:   Implements sse.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchEventStream, SseParser, type SseMessage } from "../src/index.ts";

describe("SseParser", () => {
  it("składa zdarzenia z dowolnie podzielonych kawałków", () => {
    const parser = new SseParser();
    const stream = 'retry: 2000\n\nid: 7\nevent: text.delta\ndata: {"text":"Dzień"}\n\n: keepalive\n\nid: 8\nevent: run.completed\ndata: {}\n\n';
    const messages: SseMessage[] = [];
    for (let index = 0; index < stream.length; index += 5) messages.push(...parser.push(stream.slice(index, index + 5)));
    expect(messages).toEqual([
      { id: "7", event: "text.delta", data: '{"text":"Dzień"}' },
      { id: "8", event: "run.completed", data: "{}" },
    ]);
    expect(parser.retry).toBe(2000);
    expect(parser.lastEventId).toBe("8");
  });

  it("obsługuje CRLF (także rozdzielone między kawałki), wiele linii danych i domyślny typ", () => {
    const parser = new SseParser();
    expect(parser.push("data: a\r")).toEqual([]);
    expect(parser.push("\ndata: b\r\n\r\n")).toEqual([{ id: "", event: "message", data: "a\nb" }]);
    expect(parser.push("data:bez-spacji\n\n")).toEqual([{ id: "", event: "message", data: "bez-spacji" }]);
  });

  it("pomija zdarzenie bez danych i nieznane pola", () => {
    const parser = new SseParser();
    expect(parser.push("event: pusty\n\nfoo: bar\ndata: x\n\n")).toEqual([{ id: "", event: "message", data: "x" }]);
  });
});

function streamResponse(chunks: string[], status = 200): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
  return new Response(body, { status, headers: { "Content-Type": "text/event-stream" } });
}

describe("fetchEventStream", () => {
  afterEach(() => vi.useRealTimers());

  it("wysyła nagłówek klucza i wznawia od Last-Event-ID po zerwaniu", async () => {
    const calls: Record<string, string>[] = [];
    const received: string[] = [];
    let finish: () => void = () => {};
    const done = new Promise<void>((resolve) => (finish = resolve));
    const fetchImpl = vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ ...(init?.headers as Record<string, string>) });
      if (calls.length === 1) return streamResponse(["id: 1\nevent: run.started\ndata: {}\n\n"]);
      return streamResponse(["id: 2\nevent: run.completed\ndata: {}\n\n"]);
    }) as unknown as typeof fetch;
    const stop = fetchEventStream("/api/runs/x/events", {
      headers: { Authorization: "Bearer nxd_test" },
      fetchImpl,
      retryMs: 5,
      onMessage: (message) => {
        received.push(message.event);
        if (message.event === "run.completed") finish();
      },
    });
    await done;
    stop();
    expect(received).toEqual(["run.started", "run.completed"]);
    expect(calls[0]?.Authorization).toBe("Bearer nxd_test");
    expect(calls[0]?.["Last-Event-ID"]).toBeUndefined();
    expect(calls[1]?.["Last-Event-ID"]).toBe("1");
  });

  it("kończy przy 401 bez ponawiania", async () => {
    const fetchImpl = vi.fn(async () => new Response("", { status: 401 })) as unknown as typeof fetch;
    const fatal = await new Promise<number>((resolve) => {
      fetchEventStream("/x", { headers: {}, fetchImpl, retryMs: 1, onMessage: () => {}, onFatal: resolve });
    });
    expect(fatal).toBe(401);
    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });

  /** Szybkie ponowienia, żeby test nie czekał sekundami. */
  const SZYBKO = { retryMs: 1, maxRetryMs: 2 };

  it("błędy serwera ponawia z limitem, potem woła onFatal ze statusem ostatniej odpowiedzi", async () => {
    const fetchImpl = vi.fn(async () => new Response("", { status: 503 }));
    const status = await new Promise<number>((resolve) => {
      fetchEventStream("/api/runs/r/events", {
        headers: {},
        onMessage: () => {},
        onFatal: resolve,
        fetchImpl: fetchImpl as unknown as typeof fetch,
        maxAttempts: 4,
        ...SZYBKO,
      });
    });
    expect(status).toBe(503);
    expect(fetchImpl).toHaveBeenCalledTimes(4);
  });

  it("zerwane połączenie (bez odpowiedzi) też kończy się onFatal(0) po limicie", async () => {
    const fetchImpl = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    const status = await new Promise<number>((resolve) => {
      fetchEventStream("/api/runs/r/events", {
        headers: {},
        onMessage: () => {},
        onFatal: resolve,
        fetchImpl: fetchImpl as unknown as typeof fetch,
        maxAttempts: 3,
        ...SZYBKO,
      });
    });
    expect(status).toBe(0);
    expect(fetchImpl).toHaveBeenCalledTimes(3);
  });

  it("połączenie ze zdarzeniami zeruje licznik nieudanych prób", async () => {
    const odpowiedzi = [
      () => streamResponse(["id: 7\nevent: text.delta\ndata: {}\n\n"]),
      () => new Response("", { status: 502 }),
      () => streamResponse(["id: 8\nevent: run.completed\ndata: {}\n\n"]),
    ];
    const naglowki: (string | undefined)[] = [];
    const fetchImpl = vi.fn(async (_adres: RequestInfo | URL, init?: RequestInit) => {
      naglowki.push((init?.headers as Record<string, string>)["Last-Event-ID"]);
      return (odpowiedzi.shift() ?? (() => new Response("", { status: 500 })))();
    });
    const wiadomosci: SseMessage[] = [];
    const onFatal = vi.fn();
    await new Promise<void>((koniec) => {
      const stop = fetchEventStream("/api/runs/r/events", {
        headers: {},
        onMessage: (wiadomosc) => {
          wiadomosci.push(wiadomosc);
          if (wiadomosc.event === "run.completed") {
            stop();
            koniec();
          }
        },
        onFatal,
        fetchImpl: fetchImpl as unknown as typeof fetch,
        maxAttempts: 2,
        ...SZYBKO,
      });
    });
    expect(wiadomosci.map((wiadomosc) => [wiadomosc.id, wiadomosc.event])).toEqual([
      ["7", "text.delta"],
      ["8", "run.completed"],
    ]);
    expect(naglowki).toEqual([undefined, "7", "7"]);
    expect(onFatal).not.toHaveBeenCalled();
  });

  it("zerwanie w połowie zdarzenia: wznawia od ostatniego całego zdarzenia, bez gubienia i sklejania", async () => {
    // Pierwsze połączenie urywa się w środku zdarzenia 2 (pole id już doszło, dane nie).
    const odpowiedzi = [
      () =>
        streamResponse(['retry: 1\n\nid: 1\nevent: text.delta\ndata: {"text":"a"}\n\nid: 2\nevent: text.delta\ndata: {"te']),
      () =>
        streamResponse(['retry: 1\n\nid: 2\nevent: text.delta\ndata: {"text":"b"}\n\nid: 3\nevent: run.completed\ndata: {}\n\n']),
    ];
    const naglowki: (string | undefined)[] = [];
    const fetchImpl = vi.fn(async (_adres: RequestInfo | URL, init?: RequestInit) => {
      naglowki.push((init?.headers as Record<string, string>)["Last-Event-ID"]);
      return odpowiedzi.shift()!();
    });
    const wiadomosci: SseMessage[] = [];
    await new Promise<void>((koniec) => {
      const stop = fetchEventStream("/api/runs/r/events", {
        headers: {},
        onMessage: (wiadomosc) => {
          wiadomosci.push(wiadomosc);
          if (wiadomosc.event === "run.completed") {
            stop();
            koniec();
          }
        },
        fetchImpl: fetchImpl as unknown as typeof fetch,
        ...SZYBKO,
      });
    });
    // Serwer odtwarza zdarzenia o id większym niż Last-Event-ID — przy „2” zdarzenie 2 by przepadło.
    expect(naglowki).toEqual([undefined, "1"]);
    expect(wiadomosci).toEqual([
      { id: "1", event: "text.delta", data: '{"text":"a"}' },
      { id: "2", event: "text.delta", data: '{"text":"b"}' },
      { id: "3", event: "run.completed", data: "{}" },
    ]);
    expect(wiadomosci.every((wiadomosc) => JSON.parse(wiadomosc.data))).toBe(true);
  });

  it("zatrzymanie przez śledzącego nie woła onFatal", async () => {
    const fetchImpl = vi.fn(async () => new Response("", { status: 503 }));
    const onFatal = vi.fn();
    const stop = fetchEventStream("/api/runs/r/events", {
      headers: {},
      onMessage: () => {},
      onFatal,
      fetchImpl: fetchImpl as unknown as typeof fetch,
      maxAttempts: 50,
      ...SZYBKO,
    });
    await new Promise((czekaj) => setTimeout(czekaj, 20));
    stop();
    await new Promise((czekaj) => setTimeout(czekaj, 20));
    expect(onFatal).not.toHaveBeenCalled();
  });
});

describe("SseParser — identyfikator zdarzenia", () => {
  it("Last-Event-ID zmienia dopiero zdarzenie, które doszło w całości", () => {
    const parser = new SseParser();
    parser.push("id: 5\nevent: a\ndata: {}\n\nid: 6\nevent: b\n");
    expect(parser.lastEventId).toBe("5");
    parser.reset();
    expect(parser.push("data: x\n\n")).toEqual([{ id: "5", event: "message", data: "x" }]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
