// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/agent-sse-client/src/sse.ts
// Responsibility:   Implements sse.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Strumień zdarzeń (Server-Sent Events) czytany przez fetch — jedna ścieżka dla sesji
// ciasteczkowej i dla klucza urządzenia (EventSource nie wysyła nagłówka Authorization i nie
// mówi, dlaczego połączenie padło). Ponowienia mają rosnący odstęp i limit: po nim, albo od razu
// przy 401/403/404, śledzący dostaje `onFatal` zamiast cichego ponawiania bez końca.

export interface SseMessage {
  id: string;
  event: string;
  data: string;
}

/** Przyrostowy parser formatu text/event-stream (dowolny podział na kawałki). */
export class SseParser {
  /**
   * Identyfikator ostatniego zdarzenia, które doszło w całości — wartość Last-Event-ID przy
   * wznowieniu. Pole `id:` zdarzenia przerwanego w połowie jeszcze go nie zmienia, inaczej
   * serwer pominąłby to zdarzenie przy wznowieniu.
   */
  lastEventId = "";
  retry: number | null = null;
  private buffer = "";
  private event = "";
  private data: string[] = [];
  private pendingId = "";

  /** Nowe połączenie: niedokończony wiersz i zdarzenie z zerwanego połączenia odpadają. */
  reset(): void {
    this.buffer = "";
    this.event = "";
    this.data = [];
    this.pendingId = this.lastEventId;
  }

  push(chunk: string): SseMessage[] {
    this.buffer += chunk;
    const messages: SseMessage[] = [];
    // „\r” na końcu kawałka może być początkiem „\r\n” – czeka na następny kawałek.
    const complete = this.buffer.endsWith("\r") ? this.buffer.length - 1 : this.buffer.length;
    const lines = this.buffer.slice(0, complete).split(/\r\n|\r|\n/);
    this.buffer = lines.pop() + this.buffer.slice(complete);
    for (const line of lines) {
      const message = this.line(line);
      if (message) messages.push(message);
    }
    return messages;
  }

  private line(line: string): SseMessage | null {
    if (line === "") {
      this.lastEventId = this.pendingId;
      if (this.data.length === 0) {
        this.event = "";
        return null;
      }
      const message = { id: this.lastEventId, event: this.event || "message", data: this.data.join("\n") };
      this.event = "";
      this.data = [];
      return message;
    }
    if (line.startsWith(":")) return null;
    const colon = line.indexOf(":");
    const field = colon === -1 ? line : line.slice(0, colon);
    let value = colon === -1 ? "" : line.slice(colon + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") this.event = value;
    else if (field === "data") this.data.push(value);
    else if (field === "id" && !value.includes("\0")) this.pendingId = value;
    else if (field === "retry" && /^\d+$/.test(value)) this.retry = Number(value);
    return null;
  }
}

export interface FetchStreamOptions {
  headers: Record<string, string>;
  /** Sesja ciasteczkowa używa `same-origin`; klucz urządzenia używa `omit` (nagłówek Authorization). */
  credentials?: RequestCredentials;
  onMessage: (message: SseMessage) => void;
  /**
   * Funkcja jest wywoływana na koniec śledzenia bez zdarzenia końcowego: 401, 403 albo 404 od razu (status
   * odpowiedzi) albo po wyczerpaniu ponowień (status ostatniej odpowiedzi, 0 przy zerwanym połączeniu).
   */
  onFatal?: (status: number) => void;
  fetchImpl?: typeof fetch;
  /** Odstęp pierwszego ponowienia (ms); kolejne rosną dwukrotnie, najwyżej do `maxRetryMs`. */
  retryMs?: number;
  maxRetryMs?: number;
  /**
   * Ile połączeń z rzędu może się nie udać (albo nic nie przynieść), zanim śledzenie się podda.
   * Domyślna wartość wynosi 10 przy odstępach 1–15 s, czyli około 2 minut — dłużej niż okno wydania (około 55 s).
   */
  maxAttempts?: number;
}

/** Czyta strumień zdarzeń fetch-em i wznawia połączenie od ostatniego zdarzenia (Last-Event-ID). */
export function fetchEventStream(url: string, options: FetchStreamOptions): () => void {
  const controller = new AbortController();
  const doFetch = options.fetchImpl ?? fetch.bind(globalThis);
  const parser = new SseParser();
  const retryMs = options.retryMs ?? 1000;
  const maxRetryMs = options.maxRetryMs ?? 15_000;
  const maxAttempts = options.maxAttempts ?? 10;
  let closed = false;

  const wait = (ms: number) =>
    new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, ms);
      controller.signal.addEventListener("abort", () => {
        clearTimeout(timer);
        resolve();
      });
    });

  const koniec = (status: number) => {
    closed = true;
    options.onFatal?.(status);
  };

  const run = async () => {
    // Zmienna liczy nieudane połączenia z rzędu. Połączenie, które przyniosło choć jedno zdarzenie, zeruje
    // licznik — zwykłe zerwanie w trakcie długiego zadania nie zbliża do końca śledzenia.
    let nieudane = 0;
    while (!closed) {
      let status = 0;
      let wiadomosci = 0;
      parser.reset();
      try {
        const headers: Record<string, string> = { ...options.headers, Accept: "text/event-stream" };
        if (parser.lastEventId) headers["Last-Event-ID"] = parser.lastEventId;
        const response = await doFetch(url, {
          headers,
          signal: controller.signal,
          cache: "no-store",
          credentials: options.credentials ?? "same-origin",
        });
        status = response.status;
        if (status === 401 || status === 403 || status === 404) {
          if (!closed) koniec(status);
          return;
        }
        if (!response.ok || !response.body) throw new Error(`HTTP ${status}`);
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        while (!closed) {
          const { done, value } = await reader.read();
          if (done) break;
          for (const message of parser.push(decoder.decode(value, { stream: true }))) {
            if (closed) break;
            wiadomosci += 1;
            options.onMessage(message);
          }
        }
      } catch {
        /* Przy zerwanym połączeniu następuje ponowienie niżej. */
      }
      if (closed) return;
      nieudane = wiadomosci > 0 ? 0 : nieudane + 1;
      if (nieudane >= maxAttempts) {
        koniec(status);
        return;
      }
      await wait(
        wiadomosci > 0 ? (parser.retry ?? retryMs) : Math.min(retryMs * 2 ** (nieudane - 1), maxRetryMs),
      );
    }
  };
  void run();

  return () => {
    closed = true;
    controller.abort();
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
