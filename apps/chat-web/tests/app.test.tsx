// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/app.test.tsx
// Responsibility:   Tests app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { ToastProvider } from "@nexus/design-react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ChatApi, type Fetcher } from "../src/api/client.ts";
import type { Conversation, Message } from "../src/api/types.ts";
import { App } from "../src/app.tsx";
import { LiveHub } from "../src/live/live-hub.ts";
import { LiveContext } from "../src/live/use-live.ts";
import type { SocketLike } from "../src/protocol/client.ts";

const ME = "aaaaaaaa-0000-4000-8000-000000000001";
const OTHER = "bbbbbbbb-0000-4000-8000-000000000002";
const DIRECT_ID = "11111111-1111-4111-8111-111111111111";
const GROUP_ID = "22222222-2222-4222-8222-222222222222";

function conversation(overrides: Partial<Conversation>): Conversation {
  return {
    id: DIRECT_ID,
    kind: "direct",
    title: null,
    role: "member",
    state: "active",
    member_ids: [ME, OTHER],
    last_seq: 1,
    last_read_seq: 0,
    unread_count: 1,
    last_message_at: "2026-12-01T10:00:00Z",
    muted_until: null,
    notify_level: "all",
    archived: false,
    closed: false,
    ...overrides,
  };
}

function message(seq: number, sender: string, body: string): Message {
  return {
    id: `m-${String(seq)}`,
    conversation_id: DIRECT_ID,
    seq,
    sender_id: sender,
    client_msg_id: `c-${String(seq)}`,
    kind: "text",
    body,
    reply_to_id: null,
    mentions: [],
    created_at: "2026-12-01T10:00:00Z",
    edited_at: null,
    deleted_at: null,
  };
}

const DIRECT = conversation({});
const GROUP = conversation({
  id: GROUP_ID,
  kind: "group",
  title: "Zespół projektu",
  role: "owner",
  unread_count: 0,
  last_message_at: "2026-11-30T10:00:00Z",
});

class FakeSocket implements SocketLike {
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  sent: string[] = [];
  send(data: string): void {
    this.sent.push(data);
  }
  close(): void {}
  push(frame: object): void {
    this.onmessage?.(new MessageEvent("message", { data: JSON.stringify({ v: 1, ...frame }) }));
  }
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

let root: Root;
let socket: FakeSocket;
let calls: string[];

const ROUTES: Record<string, (init: RequestInit | undefined) => Response> = {
  "GET /me": () => json({ sub: ME, name: "Anna Nowak" }),
  "GET /conversations": () => json({ items: [GROUP, DIRECT], next_cursor: null }),
  [`GET /conversations/${DIRECT_ID}/messages`]: () => json({ items: [message(1, OTHER, "Cześć, jak projekt?")] }),
  [`POST /conversations/${DIRECT_ID}/messages`]: (init) => {
    const sent = JSON.parse(String(init?.body)) as { body: string; client_msg_id: string };
    return json({ ...message(2, ME, sent.body), client_msg_id: sent.client_msg_id }, 201);
  },
  [`POST /conversations/${DIRECT_ID}/read`]: () => json({ last_read_seq: 1 }),
  "GET /settings": () =>
    json({ read_receipts: true, presence_visible: true, last_seen_visible: false, who_can_message: "contacts_and_requests" }),
  "GET /blocks": () => json({ items: [{ user_id: OTHER, created_at: "2026-11-01T10:00:00Z" }] }),
  [`DELETE /blocks/${OTHER}`]: () => new Response(null, { status: 204 }),
};

function respond(url: string, init: RequestInit | undefined): Response {
  const path = url.replace("/api/chat/v1", "").split("?")[0] ?? "";
  const handler = ROUTES[`${init?.method ?? "GET"} ${path}`];
  if (handler !== undefined) return handler(init);
  return json({ type: "about:blank", title: "Nie znaleziono", status: 404, detail: "Nie znaleziono." }, 404);
}

async function render(): Promise<void> {
  const fetcher: Fetcher = (url, init) => {
    calls.push(`${init?.method ?? "GET"} ${url}`);
    return Promise.resolve(respond(url, init));
  };
  socket = new FakeSocket();
  const hub = new LiveHub({ url: "ws://test/ws", client: { name: "test", version: "0" }, createSocket: () => socket });
  root = createRoot(document.getElementById("root") as HTMLElement);
  await act(async () => {
    hub.start();
    root.render(
      <ToastProvider>
        <LiveContext.Provider value={hub}>
          <App api={new ChatApi(fetcher)} />
        </LiveContext.Provider>
      </ToastProvider>,
    );
  });
}

async function goTo(hash: string): Promise<void> {
  await act(async () => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
}

function titles(): string[] {
  return [...document.querySelectorAll(".conversation-list-title")].map((node) => node.textContent ?? "");
}

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  document.body.innerHTML = '<div id="root"></div>';
  window.location.hash = "";
  calls = [];
});

afterEach(async () => {
  await act(async () => root.unmount());
  vi.unstubAllGlobals();
});

it("pokazuje rozmowy od najnowszej z licznikiem nieprzeczytanych i stan połączenia", async () => {
  await render();
  expect(titles()).toEqual(["Osoba bbbbbbbb", "Zespół projektu"]);
  expect(document.querySelector(".conversation-list-unread")?.textContent).toBe("Nieprzeczytane: 1");
  expect(document.querySelector(".connection-banner")?.textContent).toBe("Łączenie z czatem…");
  await act(async () => socket.push({ type: "ready", data: { connection_id: "c", session_resumed: false, heartbeat_s: 25 } }));
  expect(document.querySelector(".connection-banner")?.getAttribute("data-visible")).toBe("false");
  expect(document.body.textContent).toContain("Wybierz rozmowę");
});

it("zwiększa licznik po zdarzeniu nowej wiadomości w innej rozmowie", async () => {
  await render();
  await act(async () =>
    socket.push({
      type: "event",
      data: { stream_id: "1-0", kind: "message.sent", conversation_id: GROUP_ID, seq: 2, payload: { ...message(2, OTHER, "Nowość"), conversation_id: GROUP_ID, created_at: "2026-12-02T10:00:00Z" } },
    }),
  );
  expect(titles()).toEqual(["Zespół projektu", "Osoba bbbbbbbb"]);
  const counts = [...document.querySelectorAll(".conversation-list-unread")].map((node) => node.textContent);
  expect(counts).toEqual(["Nieprzeczytane: 1", "Nieprzeczytane: 1"]);
});

it("otwiera rozmowę, oznacza ją jako przeczytaną i wysyła wiadomość klawiszem Enter", async () => {
  await render();
  await goTo(`#/c/${DIRECT_ID}`);
  expect(document.querySelector(".thread-header-title")?.textContent).toBe("Osoba bbbbbbbb");
  expect(document.body.textContent).toContain("Cześć, jak projekt?");
  expect(calls).toContain(`POST /api/chat/v1/conversations/${DIRECT_ID}/read`);
  expect(document.querySelector(".conversation-list-unread")).toBeNull();
  const field = document.querySelector<HTMLTextAreaElement>("textarea");
  expect(field).not.toBeNull();
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")?.set;
    setter?.call(field, "Idzie dobrze");
    field?.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await act(async () => {
    field?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  });
  expect(calls).toContain(`POST /api/chat/v1/conversations/${DIRECT_ID}/messages`);
  expect(document.body.textContent).toContain("Idzie dobrze");
});

it("pokazuje ustawienia prywatności i odblokowuje osobę", async () => {
  await render();
  await goTo("#/settings");
  expect(document.querySelector("h1")?.textContent).toBe("Ustawienia czatu");
  const switches = [...document.querySelectorAll("[role=switch]")].map((node) => node.getAttribute("aria-checked"));
  expect(switches).toEqual(["true", "true", "false", "false"]);
  const unblock = [...document.querySelectorAll("button")].find((node) => node.textContent === "Odblokuj");
  await act(async () => unblock?.click());
  expect(calls).toContain(`DELETE /api/chat/v1/blocks/${OTHER}`);
  expect(document.body.textContent).toContain("Nie zablokowano nikogo.");
});

it("pokazuje komunikat dla nieznanej rozmowy", async () => {
  await render();
  await goTo("#/c/33333333-3333-4333-8333-333333333333");
  expect(document.body.textContent).toContain("Nie znaleziono rozmowy");
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
