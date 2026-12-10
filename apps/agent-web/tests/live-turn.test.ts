// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/tests/live-turn.test.ts
// Responsibility:   Implements live-turn.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { describe, expect, it } from "vitest";
import { applyEvent, historyTools, isFinished, parseEvent, startTurn, turnText, type RunEvent } from "../src/state/live-turn.ts";
import { conversationHash, parseRoute } from "../src/route.ts";

function play(events: RunEvent[]) {
  return events.reduce(applyEvent, startTurn("run-1"));
}

describe("odpowiedź ze zdarzeń przebiegu", () => {
  it("zamienia narzędzia z historii na listę działań z ujednoliconym stanem", () => {
    const tools = historyTools([
      { tool_use_id: "a", name: "web_search", status: "ok", summary: "5 źródeł", duration_ms: 10 },
      { tool_use_id: "b", name: "read_page", status: "error", summary: "", duration_ms: 5 },
      { tool_use_id: "c", name: "make_pdf", status: "running", summary: "", duration_ms: 0 },
      { tool_use_id: "d", name: "inne", status: "done", summary: "", duration_ms: 0 },
    ]);
    expect(tools.map((tool) => tool.status)).toEqual(["ok", "error", "running", "ok"]);
    expect(tools[0]).toEqual({ id: "a", name: "web_search", status: "ok", summary: "5 źródeł" });
    expect(historyTools(undefined)).toEqual([]);
  });

  it("składa tekst z delt i oddziela akapity zdarzeniem text.block", () => {
    const turn = play([
      { event: "run.started", data: {} },
      { event: "text.block", data: {} },
      { event: "text.delta", data: { text: "Sprawdzam " } },
      { event: "text.delta", data: { text: "pliki." } },
      { event: "text.block", data: {} },
      { event: "text.delta", data: { text: "Gotowe." } },
    ]);
    expect(turn.status).toBe("running");
    expect(turnText(turn)).toBe("Sprawdzam pliki.\n\nGotowe.");
  });

  it("śledzi narzędzia od startu do wyniku", () => {
    const turn = play([
      { event: "tool.started", data: { tool_use_id: "t1", name: "Wyszukiwanie" } },
      { event: "tool.started", data: { tool_use_id: "t2", name: "Odczyt pliku" } },
      { event: "tool.finished", data: { tool_use_id: "t1", status: "ok", summary: "3 wyniki" } },
      { event: "tool.finished", data: { tool_use_id: "t2", status: "error", summary: "brak pliku" } },
    ]);
    expect(turn.tools).toEqual([
      { id: "t1", name: "Wyszukiwanie", status: "ok", summary: "3 wyniki" },
      { id: "t2", name: "Odczyt pliku", status: "error", summary: "brak pliku" },
    ]);
  });

  it("pomija zdarzenia podagentów", () => {
    const turn = play([{ event: "text.delta", data: { text: "wewnętrzne", parent_tool_use_id: "t9" } }]);
    expect(turnText(turn)).toBe("");
    expect(turn.status).toBe("queued");
  });

  it.each([
    ["run.completed", "done"],
    ["run.failed", "failed"],
    ["run.cancelled", "cancelled"],
  ] as const)("zdarzenie %s kończy przebieg stanem %s", (event, status) => {
    const turn = play([{ event, data: { error: status === "done" ? "" : "Powód" } }]);
    expect(turn.status).toBe(status);
    expect(isFinished(turn)).toBe(true);
  });

  it("odczytuje dane JSON zdarzenia, a uszkodzone zastępuje pustym obiektem", () => {
    expect(parseEvent("text.delta", '{"text":"a"}')).toEqual({ event: "text.delta", data: { text: "a" } });
    expect(parseEvent("text.delta", "{uszkodzone")).toEqual({ event: "text.delta", data: {} });
    expect(parseEvent("text.delta", "7")).toEqual({ event: "text.delta", data: {} });
  });
});

describe("adresy widoków", () => {
  it("rozpoznaje rozmowę i widok startowy", () => {
    const id = "0b9f2a52-7a51-4a0c-9d0a-1f6d0e2b4c11";
    expect(parseRoute(conversationHash(id))).toEqual({ view: "conversation", id });
    expect(parseRoute("#/")).toEqual({ view: "home" });
    expect(parseRoute("#/c/nie-uuid")).toEqual({ view: "home" });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
