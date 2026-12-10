// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/state/live-turn.ts
// Responsibility:   Implements live-turn.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import type { HistoryTool, RunStatus } from "../api/types.ts";

/** Interfejs opisuje wywołanie narzędzia widoczne w trwającej odpowiedzi. */
export interface ToolActivity {
  id: string;
  name: string;
  status: "running" | "ok" | "error" | "cancelled";
  summary: string;
}

/** Interfejs opisuje odpowiedź agenta budowaną ze zdarzeń przebiegu. */
export interface LiveTurn {
  runId: string;
  status: RunStatus;
  /** Pole zawiera akapity tekstu; zdarzenie `text.block` otwiera nowy akapit. */
  blocks: string[];
  tools: ToolActivity[];
  error: string;
}

/** Interfejs opisuje zdarzenie strumienia przebiegu po odczytaniu danych JSON. */
export interface RunEvent {
  event: string;
  data: Record<string, unknown>;
}

const FINAL: Readonly<Record<string, RunStatus>> = {
  "run.completed": "done",
  "run.failed": "failed",
  "run.cancelled": "cancelled",
};

/** Funkcja zwraca pustą odpowiedź przebiegu oczekującego w kolejce. */
export function startTurn(runId: string): LiveTurn {
  return { runId, status: "queued", blocks: [], tools: [], error: "" };
}

/** Funkcja mówi, czy przebieg się zakończył (sukcesem, błędem albo przerwaniem). */
export function isFinished(turn: LiveTurn): boolean {
  return turn.status === "done" || turn.status === "failed" || turn.status === "cancelled";
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function appendText(turn: LiveTurn, chunk: string): LiveTurn {
  const blocks = turn.blocks.length === 0 ? [""] : [...turn.blocks];
  blocks[blocks.length - 1] = `${blocks[blocks.length - 1] ?? ""}${chunk}`;
  return { ...turn, blocks, status: "running" };
}

function startTool(turn: LiveTurn, data: Record<string, unknown>): LiveTurn {
  const tool: ToolActivity = { id: text(data["tool_use_id"]), name: text(data["name"]), status: "running", summary: "" };
  return { ...turn, status: "running", tools: [...turn.tools, tool] };
}

function finalToolStatus(raw: string): ToolActivity["status"] {
  return raw === "error" || raw === "cancelled" ? raw : "ok";
}

/** Funkcja zamienia narzędzia zapisane w historii na pozycje listy działań agenta. */
export function historyTools(tools: HistoryTool[] | undefined): ToolActivity[] {
  return (tools ?? []).map((tool) => ({
    id: tool.tool_use_id,
    name: tool.name,
    status: tool.status === "running" ? "running" : finalToolStatus(tool.status),
    summary: tool.summary,
  }));
}

function finishTool(turn: LiveTurn, data: Record<string, unknown>): LiveTurn {
  const id = text(data["tool_use_id"]);
  const status = finalToolStatus(text(data["status"]));
  const tools = turn.tools.map((tool) => (tool.id === id ? { ...tool, status, summary: text(data["summary"]) } : tool));
  return { ...turn, tools };
}

/** Funkcja nanosi zdarzenie strumienia na odpowiedź; zdarzenia podagentów (`parent_tool_use_id`) pomija. */
export function applyEvent(turn: LiveTurn, event: RunEvent): LiveTurn {
  if (event.data["parent_tool_use_id"] !== undefined) return turn;
  const final = FINAL[event.event];
  if (final !== undefined) return { ...turn, status: final, error: text(event.data["error"]) };
  switch (event.event) {
    case "run.started":
      return { ...turn, status: "running" };
    case "text.block":
      return { ...turn, blocks: [...turn.blocks, ""] };
    case "text.delta":
      return appendText(turn, text(event.data["text"]));
    case "tool.started":
      return startTool(turn, event.data);
    case "tool.finished":
      return finishTool(turn, event.data);
    default:
      return turn;
  }
}

/** Funkcja zwraca tekst odpowiedzi bez pustych akapitów. */
export function turnText(turn: LiveTurn): string {
  return turn.blocks
    .map((block) => block.trim())
    .filter((block) => block !== "")
    .join("\n\n");
}

/** Funkcja odczytuje dane JSON zdarzenia SSE; uszkodzone dane dają pusty obiekt. */
export function parseEvent(event: string, data: string): RunEvent {
  try {
    const parsed: unknown = JSON.parse(data);
    if (parsed !== null && typeof parsed === "object") return { event, data: parsed as Record<string, unknown> };
  } catch {
    return { event, data: {} };
  }
  return { event, data: {} };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
