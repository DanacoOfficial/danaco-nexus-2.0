// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/result-stream.ts
// Responsibility:   Implements result-stream.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type ResultStatus = "running" | "done" | "failed";

export interface ResultState {
  status: ResultStatus;
  text: string;
}

export interface ResultSource {
  addEventListener(type: string, listener: (event: MessageEvent<string>) => void): void;
  close(): void;
  onerror: ((event: Event) => void) | null;
}

export type ResultSourceFactory = (url: string, init: { withCredentials: boolean }) => ResultSource;

interface ResultEventData {
  text?: unknown;
}

function textOf(raw: string): string {
  try {
    const parsed = JSON.parse(raw) as ResultEventData | string;
    if (typeof parsed === "string") return parsed;
    return typeof parsed.text === "string" ? parsed.text : "";
  } catch {
    return raw;
  }
}

const defaultFactory: ResultSourceFactory = (url, init) => new EventSource(url, init);

/**
 * Odbiera wynik działania ze strumienia SSE `events_url`. Zdarzenia: `delta` dopisuje tekst,
 * `result` zastępuje go całością, `done` kończy, `error` kończy niepowodzeniem. Zwraca funkcję
 * zamykającą strumień.
 */
export function openResultStream(
  url: string,
  onChange: (state: ResultState) => void,
  factory: ResultSourceFactory = defaultFactory,
): () => void {
  let state: ResultState = { status: "running", text: "" };
  let source: ResultSource;
  try {
    source = factory(url, { withCredentials: true });
  } catch {
    onChange({ status: "failed", text: "" });
    return () => undefined;
  }
  const update = (next: Partial<ResultState>): void => {
    state = { ...state, ...next };
    onChange(state);
  };
  const finish = (next: Partial<ResultState>): void => {
    update(next);
    source.close();
  };
  source.addEventListener("delta", (event) => {
    update({ text: state.text + textOf(event.data) });
  });
  source.addEventListener("result", (event) => {
    update({ text: textOf(event.data) });
  });
  source.addEventListener("done", () => {
    finish({ status: "done" });
  });
  source.addEventListener("error", () => {
    finish({ status: "failed" });
  });
  source.onerror = () => {
    if (state.status === "running") finish({ status: "failed" });
  };
  return () => {
    source.close();
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
