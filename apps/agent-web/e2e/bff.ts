// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/e2e/bff.ts
// Responsibility:   Implements bff.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { readFileSync } from "node:fs";
import type { Page, Request, Route } from "@playwright/test";

type Json = Record<string, unknown>;

export const TRIP_ID = "0b9f2a52-7a51-4a0c-9d0a-1f6d0e2b4c11";
export const REPORT_ID = "6a1d7c33-2b4e-4f5a-8c9d-0e1f2a3b4c5d";
const CONTEXT_FILE = new URL("../../../contracts/fixtures/design/shell-context/valid/free.json", import.meta.url);

function shellContext(): Json {
  const base = JSON.parse(readFileSync(CONTEXT_FILE, "utf8")) as Json;
  const apps = base["apps"] as Json[];
  const agent = {
    ...apps[2],
    id: "agent",
    product_name: "Nexus Agent",
    category: "Asystent",
    summary: "Zadania wykonywane przez agenta",
    url: "https://agent.danaco-nexus.pl/",
    icon: "app-agent",
    order: 5,
    position: 0,
  };
  return { ...base, apps: [agent, ...apps] };
}

function historyItem(id: number, role: "user" | "assistant", text: string, minute: number, tools: Json[] = []): Json {
  return { id, role, run_id: null, text, file_refs: [], created_at: `2026-12-10T09:${String(minute).padStart(2, "0")}:00Z`, tools };
}

const SEARCH_TOOL = { tool_use_id: "t1", name: "Wyszukiwanie w sieci", status: "ok", summary: "12 ofert, 3 spełniają warunki", duration_ms: 2400 };

/** Klasa przechowuje stan mocka BFF agenta: rozmowy, historię, przebiegi i zapis żądań. */
export class AgentState {
  conversations: Json[] = [
    { id: TRIP_ID, title: "Wyjazd do Krakowa", updated_at: "2026-12-10T09:12:00Z", active: false, incognito: false },
    { id: REPORT_ID, title: "Raport sprzedaży za listopad", updated_at: "2026-12-09T16:40:00Z", active: false, incognito: false },
  ];
  history: Record<string, Json[]> = {
    [TRIP_ID]: [
      historyItem(1, "user", "Zaplanuj dwudniowy wyjazd do Krakowa dla czterech osób w drugiej połowie stycznia.", 10),
      historyItem(
        2,
        "assistant",
        "Proponuję wyjazd 17–18 stycznia.\n\nDzień 1: Wawel, Rynek Główny i Sukiennice, wieczorem kolacja na Kazimierzu.\n\nDzień 2: Kopalnia Soli w Wieliczce i powrót pociągiem o 18:05.",
        12,
      ),
    ],
    [REPORT_ID]: [],
  };
  requests: string[] = [];
  runs = 0;
  nextId = 100;

  find(id: string): Json | undefined {
    return this.conversations.find((item) => item["id"] === id);
  }
}

function json(route: Route, value: unknown, status = 200): Promise<void> {
  return route.fulfill({ status, contentType: "application/json", body: JSON.stringify(value) });
}

function problem(route: Route, status: number, detail: string): Promise<void> {
  return route.fulfill({ status, contentType: "application/problem+json", body: JSON.stringify({ title: "Błąd", status, detail }) });
}

function body(request: Request): Json {
  return (request.postDataJSON() ?? {}) as Json;
}

function sse(events: [string, Json][]): string {
  return events.map(([event, data], index) => `id: ${String(index + 1)}\nevent: ${event}\ndata: ${JSON.stringify(data)}\n\n`).join("");
}

function startRun(state: AgentState, route: Route, request: Request): Promise<void> {
  const payload = body(request);
  const id = String(payload["conversation_id"]);
  const text = String((payload["input"] as Json | undefined)?.["text"] ?? "");
  state.runs += 1;
  const runId = `5d2c1f60-1111-4b8a-9c3e-${String(state.runs).padStart(12, "0")}`;
  const items = state.history[id] ?? [];
  items.push(historyItem((state.nextId += 1), "user", text, 20));
  items.push(historyItem((state.nextId += 1), "assistant", "Znalazłem trzy hotele w pobliżu Rynku w cenie do 450 zł za noc.", 21, [SEARCH_TOOL]));
  state.history[id] = items;
  return json(route, { run_id: runId, conversation_id: id, status: "queued", appended: false, replayed: false }, 202);
}

const RUN_EVENTS = sse([
  ["run.started", {}],
  ["tool.started", { tool_use_id: "t1", name: "Wyszukiwanie w sieci" }],
  ["tool.finished", { tool_use_id: "t1", name: "Wyszukiwanie w sieci", status: "ok", summary: "12 ofert, 3 spełniają warunki" }],
  ["text.block", {}],
  ["text.delta", { text: "Znalazłem trzy hotele w pobliżu Rynku " }],
  ["text.delta", { text: "w cenie do 450 zł za noc." }],
  ["run.completed", { error: "", usage: {} }],
]);

function createConversation(state: AgentState, route: Route): Promise<void> {
  const id = `9e8d7c6b-0000-4000-8000-${String((state.nextId += 1)).padStart(12, "0")}`;
  const item = { id, title: "Nowa rozmowa", updated_at: "2026-12-10T10:00:00Z", active: false, incognito: false };
  state.conversations.unshift(item);
  state.history[id] = [];
  return json(route, item, 201);
}

type Handler = (state: AgentState, route: Route, match: RegExpExecArray, request: Request) => Promise<void>;

const ROUTES: readonly [string, RegExp, Handler][] = [
  ["GET", /^\/shell\/context$/, (_state, route) => json(route, shellContext())],
  ["GET", /^\/conversations$/, (state, route) => json(route, state.conversations)],
  ["POST", /^\/conversations$/, (state, route) => createConversation(state, route)],
  ["GET", /^\/conversations\/([^/]+)$/, (state, route, match) => {
    const item = state.find(match[1] ?? "");
    return item === undefined ? problem(route, 404, "Nie znaleziono rozmowy.") : json(route, { ...item, active_run: null });
  }],
  ["PATCH", /^\/conversations\/([^/]+)$/, (state, route, match, request) => {
    const item = state.find(match[1] ?? "");
    if (item === undefined) return problem(route, 404, "Nie znaleziono rozmowy.");
    item["title"] = body(request)["title"];
    return json(route, { id: item["id"], title: item["title"] });
  }],
  ["DELETE", /^\/conversations\/([^/]+)$/, (state, route, match) => {
    state.conversations = state.conversations.filter((item) => item["id"] !== match[1]);
    return json(route, { deleted: true });
  }],
  ["GET", /^\/conversations\/([^/]+)\/messages$/, (state, route, match) => json(route, { items: state.history[match[1] ?? ""] ?? [], next_before_id: null })],
  ["POST", /^\/runs$/, (state, route, _match, request) => startRun(state, route, request)],
  ["GET", /^\/runs\/([^/]+)\/events$/, (_state, route) => route.fulfill({ status: 200, contentType: "text/event-stream", body: RUN_EVENTS })],
  ["POST", /^\/runs\/([^/]+)\/cancel$/, (_state, route) => json(route, { status: "cancelled" })],
];

/** Funkcja kieruje trasy `/api/agent/v1/*` strony do mocka BFF agenta. */
export async function mockAgent(page: Page, state = new AgentState()): Promise<AgentState> {
  await page.route("**/api/agent/v1/**", (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.replace("/api/agent/v1", "");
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
