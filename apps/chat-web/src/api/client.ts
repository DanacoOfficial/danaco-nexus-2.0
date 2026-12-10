// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/api/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { API_PREFIX } from "../api-prefix.ts";
import { ApiError, readProblem } from "./problem.ts";
import type {
  BlockItem,
  ChatSettings,
  Conversation,
  ConversationPage,
  LookupResult,
  Me,
  Member,
  Message,
  MessagePage,
  NotifyLevel,
  ReportDraft,
  Role,
} from "./types.ts";

/** Typ opisuje funkcję wysyłającą żądanie HTTP (domyślnie `fetch`). */
export type Fetcher = (input: string, init?: RequestInit) => Promise<Response>;

/** Interfejs opisuje zmianę własnych ustawień członkostwa w rozmowie. */
export interface MembershipChange {
  muted_until?: string | null;
  notify_level?: NotifyLevel;
  archived?: boolean;
}

function query(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) search.set(key, String(value));
  }
  const text = search.toString();
  return text === "" ? "" : `?${text}`;
}

const JSON_HEADERS = { "Content-Type": "application/json" };

function body(value: unknown): RequestInit {
  return { headers: JSON_HEADERS, body: JSON.stringify(value) };
}

/** Klasa wywołuje trasy `/api/chat/v1` z ciasteczkiem sesji BFF tego samego pochodzenia. */
export class ChatApi {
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

  me(): Promise<Me> {
    return this.#json("/me");
  }

  conversations(cursor?: string): Promise<ConversationPage> {
    return this.#json(`/conversations${query({ cursor, limit: 100 })}`);
  }

  conversation(id: string): Promise<Conversation> {
    return this.#json(`/conversations/${id}`);
  }

  createDirect(userId: string): Promise<Conversation> {
    return this.#json("/conversations", { method: "POST", ...body({ kind: "direct", member_ids: [userId] }) });
  }

  createGroup(title: string, memberIds: readonly string[]): Promise<Conversation> {
    return this.#json("/conversations", {
      method: "POST",
      ...body({ kind: "group", title, member_ids: memberIds }),
    });
  }

  rename(id: string, title: string): Promise<Conversation> {
    return this.#json(`/conversations/${id}`, { method: "PATCH", ...body({ title }) });
  }

  async hide(id: string): Promise<void> {
    await this.#send(`/conversations/${id}`, { method: "DELETE" });
  }

  members(id: string): Promise<Member[]> {
    return this.#json(`/conversations/${id}/members`);
  }

  addMembers(id: string, memberIds: readonly string[]): Promise<{ added: string[] }> {
    return this.#json(`/conversations/${id}/members`, { method: "POST", ...body({ member_ids: memberIds }) });
  }

  async removeMember(id: string, userId: string): Promise<void> {
    await this.#send(`/conversations/${id}/members/${userId}`, { method: "DELETE" });
  }

  async changeRole(id: string, userId: string, role: Role): Promise<void> {
    await this.#send(`/conversations/${id}/members/${userId}`, { method: "PATCH", ...body({ role }) });
  }

  membership(id: string, change: MembershipChange): Promise<Conversation> {
    return this.#json(`/conversations/${id}/membership`, { method: "PATCH", ...body(change) });
  }

  async decideRequest(id: string, accept: boolean): Promise<void> {
    await this.#send(`/conversations/${id}/request/${accept ? "accept" : "decline"}`, { method: "POST" });
  }

  history(id: string, options: { before?: number; after?: number; limit?: number } = {}): Promise<MessagePage> {
    const params = { before_seq: options.before, after_seq: options.after, limit: options.limit ?? 50 };
    return this.#json(`/conversations/${id}/messages${query(params)}`);
  }

  send(id: string, clientMsgId: string, text: string): Promise<Message> {
    return this.#json(`/conversations/${id}/messages`, {
      method: "POST",
      ...body({ client_msg_id: clientMsgId, body: text }),
    });
  }

  edit(messageId: string, text: string): Promise<Message> {
    return this.#json(`/messages/${messageId}`, { method: "PATCH", ...body({ body: text }) });
  }

  async remove(messageId: string, scope: "me" | "all"): Promise<void> {
    await this.#send(`/messages/${messageId}${query({ scope })}`, { method: "DELETE" });
  }

  read(id: string, seq: number): Promise<{ last_read_seq: number }> {
    return this.#json(`/conversations/${id}/read`, { method: "POST", ...body({ seq }) });
  }

  async blocks(): Promise<BlockItem[]> {
    return (await this.#json<{ items: BlockItem[] }>("/blocks")).items;
  }

  async block(userId: string): Promise<void> {
    await this.#send("/blocks", { method: "POST", ...body({ user_id: userId }) });
  }

  async unblock(userId: string): Promise<void> {
    await this.#send(`/blocks/${userId}`, { method: "DELETE" });
  }

  report(draft: ReportDraft): Promise<{ id: string; state: string }> {
    return this.#json("/reports", { method: "POST", ...body(draft) });
  }

  settings(): Promise<ChatSettings> {
    return this.#json("/settings");
  }

  saveSettings(settings: ChatSettings): Promise<ChatSettings> {
    return this.#json("/settings", { method: "PUT", ...body(settings) });
  }

  lookup(address: string): Promise<LookupResult> {
    return this.#json(`/users/lookup${query({ address })}`);
  }

  /** Metoda zwraca nazwy wyświetlane kont (BFF, najwyżej 100 identyfikatorów w jednym żądaniu). */
  async people(ids: readonly string[]): Promise<LookupResult[]> {
    return (await this.#json<{ items: LookupResult[] }>(`/people${query({ ids: ids.join(",") })}`)).items;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
