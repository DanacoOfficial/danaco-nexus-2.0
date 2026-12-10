// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/tests/app.test.tsx
// Responsibility:   Implements app.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { ToastProvider } from "@nexus/design-react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { AgentApi } from "../src/api/client.ts";
import type { HistoryItem } from "../src/api/types.ts";
import { App } from "../src/app.tsx";

const CONVERSATION_ID = "0b9f2a52-7a51-4a0c-9d0a-1f6d0e2b4c11";
const RUN_ID = "5d2c1f60-1111-4b8a-9c3e-2a7b6c5d4e3f";

const SSE_BODY = [
  "id: 1\nevent: run.started\ndata: {}\n\n",
  "id: 2\nevent: text.block\ndata: {}\n\n",
  'id: 3\nevent: tool.started\ndata: {"tool_use_id":"t1","name":"Wyszukiwanie w sieci"}\n\n',
  'id: 4\nevent: tool.finished\ndata: {"tool_use_id":"t1","status":"ok","summary":"5 źródeł"}\n\n',
  'id: 5\nevent: text.delta\ndata: {"text":"Plan podróży jest gotowy."}\n\n',
  'id: 6\nevent: run.completed\ndata: {"error":""}\n\n',
].join("");

interface Recorded {
  method: string;
  path: string;
  headers: Record<string, string>;
  body: string;
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function sse(text: string): Response {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(new TextEncoder().encode(text));
      controller.close();
    },
  });
  return new Response(stream, { status: 200, headers: { "Content-Type": "text/event-stream" } });
}

let calls: Recorded[] = [];
let finished = false;

function history() {
  const items: HistoryItem[] = [{ id: 1, role: "user", run_id: null, text: "Zaplanuj wyjazd", file_refs: [], created_at: "2026-12-10T09:00:00Z" }];
  if (finished) {
    items.push({ id: 2, role: "user", run_id: RUN_ID, text: "Dodaj noclegi", file_refs: [], created_at: "2026-12-10T09:05:00Z" });
    items.push({ id: 3, role: "assistant", run_id: RUN_ID, text: "Plan podróży jest gotowy.", file_refs: [], created_at: "2026-12-10T09:06:00Z" });
  }
  return { items, next_before_id: null };
}

const ROUTES: Record<string, (call: Recorded) => Response> = {
  "GET /api/agent/v1/conversations": () =>
    json([{ id: CONVERSATION_ID, title: "Wyjazd do Krakowa", updated_at: "2026-12-10T09:00:00Z", active: false, incognito: false }]),
  [`GET /api/agent/v1/conversations/${CONVERSATION_ID}`]: () =>
    json({ id: CONVERSATION_ID, title: "Wyjazd do Krakowa", incognito: false, active_run: null }),
  [`GET /api/agent/v1/conversations/${CONVERSATION_ID}/messages`]: () => json(history()),
  "POST /api/agent/v1/runs": () =>
    json({ run_id: RUN_ID, conversation_id: CONVERSATION_ID, status: "queued", appended: false, replayed: false }, 202),
  [`GET /api/agent/v1/runs/${RUN_ID}/events`]: () => {
    finished = true;
    return sse(SSE_BODY);
  },
};

async function respond(input: string | URL | Request, init?: RequestInit): Promise<Response> {
  const url = new URL(String(input), "http://agent.test");
  const call: Recorded = {
    method: init?.method ?? "GET",
    path: url.pathname,
    headers: Object.fromEntries(new Headers(init?.headers).entries()),
    body: typeof init?.body === "string" ? init.body : "",
  };
  calls.push(call);
  const handler = ROUTES[`${call.method} ${call.path}`];
  return handler === undefined ? json({ type: "about:blank", title: "Nie znaleziono" }, 404) : handler(call);
}

let container: HTMLDivElement;
let root: Root;

beforeEach(() => {
  calls = [];
  finished = false;
  window.location.hash = "#/";
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  vi.stubGlobal("fetch", vi.fn(respond));
  container = document.createElement("div");
  document.body.append(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
  vi.unstubAllGlobals();
});

async function flush(): Promise<void> {
  for (let round = 0; round < 6; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(): Promise<void> {
  const api = new AgentApi((input, init) => fetch(input, init));
  act(() => {
    root.render(
      <ToastProvider>
        <App api={api} />
      </ToastProvider>,
    );
  });
  await flush();
}

it("pokazuje listę rozmów i zachętę do wyboru rozmowy", async () => {
  await render();
  expect(container.textContent).toContain("Wyjazd do Krakowa");
  expect(container.textContent).toContain("Wybierz rozmowę albo zacznij nową");
});

it("otwiera rozmowę, wysyła polecenie z kluczem idempotencji i pokazuje odpowiedź ze strumienia", async () => {
  window.location.hash = `#/c/${CONVERSATION_ID}`;
  await render();
  expect(container.textContent).toContain("Zaplanuj wyjazd");
  const field = container.querySelector("textarea");
  expect(field).not.toBeNull();
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")?.set;
    setter?.call(field, "Dodaj noclegi");
    field?.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await act(async () => {
    container.querySelector("form")?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await flush();
  const start = calls.find((call) => call.method === "POST" && call.path === "/api/agent/v1/runs");
  expect(start?.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
  expect(JSON.parse(start?.body ?? "{}")).toMatchObject({ conversation_id: CONVERSATION_ID, input: { text: "Dodaj noclegi" } });
  expect(calls.some((call) => call.path === `/api/agent/v1/runs/${RUN_ID}/events`)).toBe(true);
  expect(container.textContent).toContain("Plan podróży jest gotowy.");
});

it("pokazuje błąd API przy wysyłce", async () => {
  ROUTES["POST /api/agent/v1/runs"] = () =>
    json({ type: "https://errors.danaco-nexus.pl/insufficient-credits", title: "Brak kredytów", detail: "Brak kredytów na koncie." }, 402);
  window.location.hash = `#/c/${CONVERSATION_ID}`;
  await render();
  const field = container.querySelector("textarea");
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")?.set;
    setter?.call(field, "Zrób raport");
    field?.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await act(async () => {
    container.querySelector("form")?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await flush();
  expect(container.querySelector('[role="alert"]')?.textContent).toBe("Brak kredytów na koncie.");
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
