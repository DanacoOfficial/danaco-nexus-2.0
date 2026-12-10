// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/e2e/bff.ts
// Responsibility:   Mocks the chat BFF and broker for end-to-end tests.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import type { Page, Request, Route, WebSocketRoute } from "@playwright/test";

type Json = Record<string, unknown>;

export const ME = "aaaaaaaa-0000-4000-8000-000000000001";
export const JAN = "bbbbbbbb-0000-4000-8000-000000000002";
export const EWA = "cccccccc-0000-4000-8000-000000000003";
export const DIRECT_ID = "11111111-1111-4111-8111-111111111111";
export const GROUP_ID = "22222222-2222-4222-8222-222222222222";
export const REQUEST_ID = "33333333-3333-4333-8333-333333333333";

const CONTEXT_FILE = new URL("../../../contracts/fixtures/design/shell-context/valid/free.json", import.meta.url);
export const ADAM = "dddddddd-0000-4000-8000-000000000004";

const PEOPLE: Record<string, { sub: string; display_name: string }> = {
  "marta@nexus.mail.pl": { sub: JAN, display_name: "Marta Zielińska" },
  "ewa@nexus.mail.pl": { sub: EWA, display_name: "Ewa Wiśniewska" },
  "adam@nexus.mail.pl": { sub: ADAM, display_name: "Adam Nowicki" },
};
const DIRECTORY = new Map([[ME, "Jan Kowalski"], ...Object.values(PEOPLE).map((person) => [person.sub, person.display_name] as const)]);

function shellContext(): Json {
  const base = JSON.parse(readFileSync(CONTEXT_FILE, "utf8")) as Json;
  const links = Object.entries(base["links"] as Json).map(([key, value]) => [
    key,
    typeof value === "string" ? value.replaceAll("/calendar/", "/chat/").replace("from=calendar", "from=chat") : value,
  ]);
  const apps = base["apps"] as Json[];
  const chat = { ...apps[2], id: "chat", product_name: "Nexus Chat", category: "Komunikacja", summary: "Rozmowy i grupy", url: "https://chat.danaco-nexus.pl/", icon: "app-chat", order: 20, position: 2 };
  return { ...base, apps: [...apps, chat], links: Object.fromEntries(links) };
}

function last(messages: Json[]): Json | null {
  const item = messages.at(-1);
  if (item === undefined) return null;
  return { sender_id: item["sender_id"], kind: item["kind"], preview: String(item["body"]).slice(0, 140), deleted: false };
}

function conversation(id: string, overrides: Json): Json {
  return {
    id,
    kind: "direct",
    title: null,
    role: "member",
    state: "active",
    member_ids: [ME, JAN],
    last_seq: 2,
    last_read_seq: 1,
    unread_count: 1,
    last_message_at: "2026-12-10T08:30:00Z",
    muted_until: null,
    notify_level: "all",
    archived: false,
    closed: false,
    ...overrides,
  };
}

/** Funkcja buduje wiadomość w kształcie odpowiedzi API czatu. */
export function message(conversationId: string, seq: number, sender: string, body: string, minute = 0): Json {
  return {
    id: `${conversationId.slice(0, 4)}-m${String(seq)}`,
    conversation_id: conversationId,
    seq,
    sender_id: sender,
    client_msg_id: `seed-${String(seq)}`,
    kind: "text",
    body,
    reply_to_id: null,
    mentions: [],
    created_at: new Date(Date.UTC(2026, 11, 10, 8, 20 + minute)).toISOString(),
    edited_at: null,
    deleted_at: null,
  };
}

/** Klasa przechowuje stan mocka BFF i brokera czatu dla jednego testu. */
export class ChatState {
  conversations: Json[] = [
    conversation(DIRECT_ID, {}),
    conversation(GROUP_ID, { kind: "group", title: "Zespół projektu", role: "owner", member_ids: [ME, JAN, EWA, ADAM], unread_count: 0, last_message_at: "2026-12-09T16:00:00Z", last_read_seq: 1, last_seq: 1 }),
    conversation(REQUEST_ID, { state: "request", member_ids: [ME, EWA], last_message_at: "2026-12-08T12:00:00Z", last_seq: 1, last_read_seq: 0 }),
  ];
  messages: Record<string, Json[]> = {
    [DIRECT_ID]: [
      message(DIRECT_ID, 1, ME, "Cześć Marto, masz chwilę przed spotkaniem z klientem?"),
      message(DIRECT_ID, 2, JAN, "Tak, o co chodzi? Mogę zadzwonić za dziesięć minut.", 5),
    ],
    [GROUP_ID]: [message(GROUP_ID, 1, EWA, "Spotkanie zespołu jutro o 10:00, sala 2.")],
    [REQUEST_ID]: [message(REQUEST_ID, 1, EWA, "Dzień dobry, piszę w sprawie oferty.")],
  };
  settings: Json = { read_receipts: true, presence_visible: true, last_seen_visible: true, who_can_message: "contacts_and_requests" };
  blocks: Json[] = [];
  requests: string[] = [];
  socket: WebSocketRoute | undefined;
  #stream = 0;

  find(id: string): Json | undefined {
    return this.conversations.find((item) => item["id"] === id);
  }

  /** Metoda wysyła ramkę zdarzenia przez mock brokera. */
  event(kind: string, conversationId: string, payload: Json): void {
    this.#stream += 1;
    const seq = typeof payload["seq"] === "number" ? payload["seq"] : 0;
    this.frame({ type: "event", data: { stream_id: `${String(this.#stream)}-0`, kind, conversation_id: conversationId, seq, payload } });
  }

  frame(frame: Json): void {
    this.socket?.send(JSON.stringify({ v: 1, ...frame }));
  }
}

function json(route: Route, body: unknown, status = 200): Promise<void> {
  return route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
}

function problem(route: Route, status: number, detail: string): Promise<void> {
  return route.fulfill({ status, contentType: "application/problem+json", body: JSON.stringify({ type: "about:blank", title: "Błąd", status, detail }) });
}

function body(request: Request): Json {
  return (request.postDataJSON() ?? {}) as Json;
}

type Handler = (state: ChatState, route: Route, match: RegExpExecArray, request: Request) => Promise<void>;

function sendMessage(state: ChatState, route: Route, match: RegExpExecArray, request: Request): Promise<void> {
  const id = match[1] ?? "";
  const draft = body(request);
  const list = state.messages[id] ?? [];
  const seq = list.length + 1;
  const created = { ...message(id, seq, ME, String(draft["body"]), 30), client_msg_id: draft["client_msg_id"], created_at: new Date().toISOString() };
  list.push(created);
  state.messages[id] = list;
  const item = state.find(id);
  if (item !== undefined) Object.assign(item, { last_seq: seq, last_read_seq: seq, last_message_at: created.created_at });
  return json(route, created, 201);
}

function createConversation(state: ChatState, route: Route, _match: RegExpExecArray, request: Request): Promise<void> {
  const draft = body(request);
  const members = draft["member_ids"] as string[];
  const id = `44444444-4444-4444-8444-44444444444${String(state.conversations.length)}`;
  const group = draft["kind"] === "group";
  const created = conversation(id, { kind: draft["kind"], title: draft["title"] ?? null, role: group ? "owner" : "member", member_ids: [ME, ...members], last_seq: 0, last_read_seq: 0, unread_count: 0, last_message_at: new Date().toISOString() });
  state.conversations.push(created);
  state.messages[id] = [];
  return json(route, created, 201);
}

function members(state: ChatState, route: Route, match: RegExpExecArray): Promise<void> {
  const item = state.find(match[1] ?? "");
  const ids = (item?.["member_ids"] as string[] | undefined) ?? [];
  return json(route, ids.map((sub, index) => ({ user_id: sub, role: index === 0 ? "owner" : "member", state: "active", joined_at: "2026-12-01T10:00:00Z" })));
}

function update(state: ChatState, route: Route, match: RegExpExecArray, request: Request): Promise<void> {
  const item = state.find(match[1] ?? "");
  if (item === undefined) return problem(route, 404, "Nie znaleziono rozmowy.");
  Object.assign(item, body(request));
  return json(route, item);
}

function decide(state: ChatState, route: Route, match: RegExpExecArray): Promise<void> {
  const item = state.find(match[1] ?? "");
  if (item === undefined) return problem(route, 404, "Nie znaleziono rozmowy.");
  if (match[2] === "accept") item["state"] = "active";
  else state.conversations = state.conversations.filter((candidate) => candidate !== item);
  return route.fulfill({ status: 204 });
}

const ROUTES: readonly [string, RegExp, Handler][] = [
  ["GET", /^\/me$/, (_state, route) => json(route, { sub: ME, name: "Jan Kowalski" })],
  ["GET", /^\/people$/, (_state, route, _match, request) => {
    const ids = (new URL(request.url()).searchParams.get("ids") ?? "").split(",");
    return json(route, { items: ids.filter((sub) => DIRECTORY.has(sub)).map((sub) => ({ sub, display_name: DIRECTORY.get(sub) })) });
  }],
  ["GET", /^\/shell\/context$/, (_state, route) => json(route, shellContext())],
  ["GET", /^\/conversations$/, (state, route) =>
    json(route, { items: state.conversations.map((item) => ({ ...item, last_message: last(state.messages[String(item["id"])] ?? []) })), next_cursor: null })],
  ["POST", /^\/conversations$/, createConversation],
  ["GET", /^\/conversations\/([^/]+)$/, (state, route, match) => {
    const item = state.find(match[1] ?? "");
    return item === undefined ? problem(route, 404, "Nie znaleziono rozmowy.") : json(route, item);
  }],
  ["PATCH", /^\/conversations\/([^/]+)(?:\/membership)?$/, update],
  ["GET", /^\/conversations\/([^/]+)\/messages$/, (state, route, match) => json(route, { items: state.messages[match[1] ?? ""] ?? [] })],
  ["POST", /^\/conversations\/([^/]+)\/messages$/, sendMessage],
  ["POST", /^\/conversations\/([^/]+)\/read$/, (_state, route, _match, request) => json(route, { last_read_seq: body(request)["seq"] })],
  ["GET", /^\/conversations\/([^/]+)\/members$/, members],
  ["POST", /^\/conversations\/([^/]+)\/request\/(accept|decline)$/, decide],
  ["GET", /^\/settings$/, (state, route) => json(route, state.settings)],
  ["PUT", /^\/settings$/, (state, route, _match, request) => {
    state.settings = body(request);
    return json(route, state.settings);
  }],
  ["GET", /^\/blocks$/, (state, route) => json(route, { items: state.blocks })],
  ["DELETE", /^\/blocks\/([^/]+)$/, (state, route, match) => {
    state.blocks = state.blocks.filter((item) => item["user_id"] !== match[1]);
    return route.fulfill({ status: 204 });
  }],
  ["GET", /^\/users\/lookup$/, (_state, route, _match, request) => {
    const address = new URL(request.url()).searchParams.get("address") ?? "";
    const person = PEOPLE[address];
    return person === undefined ? problem(route, 404, "Nie znaleziono konta.") : json(route, person);
  }],
];

/** Funkcja kieruje trasy `/api/chat/v1/*` i gniazdo `/api/chat/v1/ws` strony do mocka BFF i brokera. */
export async function mockChat(page: Page, state = new ChatState()): Promise<ChatState> {
  await page.routeWebSocket("**/api/chat/v1/ws", (socket) => {
    state.socket = socket;
    socket.onMessage((raw) => {
      const frame = JSON.parse(String(raw)) as { type: string };
      if (frame.type === "hello") state.frame({ type: "ready", data: { connection_id: "e2e", session_resumed: false, heartbeat_s: 25 } });
      if (frame.type === "ping") state.frame({ type: "pong", data: {} });
    });
  });
  await page.route("**/api/chat/v1/**", (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.replace("/api/chat/v1", "");
    state.requests.push(`${request.method()} ${path}`);
    for (const [method, pattern, handler] of ROUTES) {
      const match = pattern.exec(path);
      if (match !== null && method === request.method()) return handler(state, route, match, request);
    }
    return problem(route, 404, "Nie znaleziono trasy.");
  });
  return state;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
