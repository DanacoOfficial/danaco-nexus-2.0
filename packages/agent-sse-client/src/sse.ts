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
    if (line === "") return this.dispatch();
    if (!line.startsWith(":")) this.field(line);
    return null;
  }

  /** Pusty wiersz kończy zdarzenie: bez pól `data:` zdarzenie przepada, ale jego `id:` zostaje. */
  private dispatch(): SseMessage | null {
    this.lastEventId = this.pendingId;
    const { event, data } = this;
    this.event = "";
    this.data = [];
    if (data.length === 0) return null;
    return { id: this.lastEventId, event: event || "message", data: data.join("\n") };
  }

  private field(line: string): void {
    const colon = line.indexOf(":");
    const name = colon === -1 ? line : line.slice(0, colon);
    const raw = colon === -1 ? "" : line.slice(colon + 1);
    const value = raw.startsWith(" ") ? raw.slice(1) : raw;
    if (name === "event") this.event = value;
    else if (name === "data") this.data.push(value);
    else if (name === "id" && !value.includes("\0")) this.pendingId = value;
    else if (name === "retry" && /^\d+$/.test(value)) this.retry = Number(value);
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

/** Zbiór zawiera statusy odpowiedzi, które kończą śledzenie od razu, bez ponowień. */
const FATAL_STATUSES = new Set([401, 403, 404]);

/** Interfejs opisuje wynik połączenia: status odpowiedzi (0 przy zerwaniu) i liczbę zdarzeń. */
interface Attempt {
  status: number;
  messages: number;
  fatal: boolean;
}

/** Klasa śledzi jeden strumień: łączy się, czyta zdarzenia i ponawia z rosnącym odstępem. */
class StreamFollower {
  private readonly url: string;
  private readonly options: FetchStreamOptions;
  private readonly controller = new AbortController();
  private readonly parser = new SseParser();
  private readonly doFetch: typeof fetch;
  private readonly retryMs: number;
  private readonly maxRetryMs: number;
  private readonly maxAttempts: number;
  private closed = false;

  constructor(url: string, options: FetchStreamOptions) {
    this.url = url;
    this.options = options;
    this.doFetch = options.fetchImpl ?? fetch.bind(globalThis);
    this.retryMs = options.retryMs ?? 1000;
    this.maxRetryMs = options.maxRetryMs ?? 15_000;
    this.maxAttempts = options.maxAttempts ?? 10;
  }

  stop(): void {
    this.closed = true;
    this.controller.abort();
  }

  async run(): Promise<void> {
    // Zmienna liczy nieudane połączenia z rzędu. Połączenie, które przyniosło choć jedno zdarzenie,
    // zeruje licznik — zwykłe zerwanie w trakcie długiego zadania nie zbliża do końca śledzenia.
    let failed = 0;
    while (!this.closed) {
      const attempt = await this.attempt();
      if (this.closed) return;
      failed = attempt.messages > 0 ? 0 : failed + 1;
      if (attempt.fatal || failed >= this.maxAttempts) {
        this.finish(attempt.status);
        return;
      }
      await this.wait(this.delay(attempt.messages, failed));
    }
  }

  private async attempt(): Promise<Attempt> {
    const result: Attempt = { status: 0, messages: 0, fatal: false };
    this.parser.reset();
    try {
      const response = await this.doFetch(this.url, this.request());
      result.status = response.status;
      result.fatal = FATAL_STATUSES.has(response.status);
      if (result.fatal) return result;
      if (!response.ok || !response.body) throw new Error(`HTTP ${response.status}`);
      await this.read(response.body, result);
    } catch {
      /* Przy zerwanym połączeniu następuje ponowienie. */
    }
    return result;
  }

  private request(): RequestInit {
    const headers: Record<string, string> = { ...this.options.headers, Accept: "text/event-stream" };
    if (this.parser.lastEventId) headers["Last-Event-ID"] = this.parser.lastEventId;
    return {
      headers,
      signal: this.controller.signal,
      cache: "no-store",
      credentials: this.options.credentials ?? "same-origin",
    };
  }

  private async read(body: ReadableStream<Uint8Array>, result: Attempt): Promise<void> {
    const reader = body.getReader();
    const decoder = new TextDecoder();
    while (!this.closed) {
      const { done, value } = await reader.read();
      if (done) return;
      this.deliver(decoder.decode(value, { stream: true }), result);
    }
  }

  private deliver(text: string, result: Attempt): void {
    for (const message of this.parser.push(text)) {
      if (this.closed) return;
      result.messages += 1;
      this.options.onMessage(message);
    }
  }

  private delay(messages: number, failed: number): number {
    if (messages > 0) return this.parser.retry ?? this.retryMs;
    return Math.min(this.retryMs * 2 ** (failed - 1), this.maxRetryMs);
  }

  private finish(status: number): void {
    this.closed = true;
    this.options.onFatal?.(status);
  }

  private wait(ms: number): Promise<void> {
    return new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, ms);
      this.controller.signal.addEventListener("abort", () => {
        clearTimeout(timer);
        resolve();
      });
    });
  }
}

/** Czyta strumień zdarzeń fetch-em i wznawia połączenie od ostatniego zdarzenia (Last-Event-ID). */
export function fetchEventStream(url: string, options: FetchStreamOptions): () => void {
  const follower = new StreamFollower(url, options);
  void follower.run();
  return () => follower.stop();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
