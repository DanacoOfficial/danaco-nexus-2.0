// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/api/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { API_PREFIX } from "../api-prefix.ts";
import { ApiError, readProblem } from "./problem.ts";
import type { Conversation, ConversationDetail, HistoryPage, RunAccepted } from "./types.ts";

/** Typ opisuje funkcję wysyłającą żądanie HTTP (domyślnie `fetch`). */
export type Fetcher = (input: string, init?: RequestInit) => Promise<Response>;

const JSON_HEADERS = { "Content-Type": "application/json" };

function body(value: unknown): RequestInit {
  return { headers: JSON_HEADERS, body: JSON.stringify(value) };
}

/** Funkcja zwraca nowy klucz idempotencji wysyłki; ponowienie tej samej wysyłki używa tego samego klucza. */
export function newIdempotencyKey(): string {
  return crypto.randomUUID();
}

/** Klasa wywołuje trasy `/api/agent/v1` z ciasteczkiem sesji BFF tego samego pochodzenia. */
export class AgentApi {
  readonly #fetch: Fetcher;
  readonly #onUnauthorized: () => void;

  constructor(fetcher: Fetcher, onUnauthorized: () => void = () => undefined) {
    this.#fetch = fetcher;
    this.#onUnauthorized = onUnauthorized;
  }

  async #send(path: string, init: RequestInit = {}): Promise<Response> {
    const response = await this.#fetch(`${API_PREFIX}${path}`, {
      credentials: "same-origin",
      ...init,
      headers: { Accept: "application/json", ...init.headers },
    });
    if (response.ok) return response;
    if (response.status === 401) this.#onUnauthorized();
    throw new ApiError(await readProblem(response));
  }

  async #json<T>(path: string, init: RequestInit = {}): Promise<T> {
    return (await (await this.#send(path, init)).json()) as T;
  }

  conversations(): Promise<Conversation[]> {
    return this.#json("/conversations");
  }

  conversation(id: string): Promise<ConversationDetail> {
    return this.#json(`/conversations/${encodeURIComponent(id)}`);
  }

  history(id: string, beforeId?: number): Promise<HistoryPage> {
    const cursor = beforeId === undefined ? "" : `&before_id=${String(beforeId)}`;
    return this.#json(`/conversations/${encodeURIComponent(id)}/messages?limit=50${cursor}`);
  }

  createConversation(incognito: boolean): Promise<Conversation> {
    return this.#json("/conversations", { method: "POST", ...body({ incognito }) });
  }

  rename(id: string, title: string): Promise<{ id: string; title: string }> {
    return this.#json(`/conversations/${encodeURIComponent(id)}`, { method: "PATCH", ...body({ title }) });
  }

  async remove(id: string): Promise<void> {
    await this.#send(`/conversations/${encodeURIComponent(id)}`, { method: "DELETE" });
  }

  startRun(conversationId: string, text: string, key: string): Promise<RunAccepted> {
    const payload = { conversation_id: conversationId, source_app: "agent", mode: "chat", input: { text } };
    const init = body(payload);
    return this.#json("/runs", { method: "POST", ...init, headers: { ...JSON_HEADERS, "Idempotency-Key": key } });
  }

  async cancel(runId: string): Promise<void> {
    await this.#send(`/runs/${encodeURIComponent(runId)}/cancel`, { method: "POST" });
  }

  /** Funkcja zwraca adres strumienia zdarzeń przebiegu dla klienta SSE. */
  eventsUrl(runId: string): string {
    return `${API_PREFIX}/runs/${encodeURIComponent(runId)}/events`;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
