// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/state/use-run-stream.ts
// Responsibility:   Implements use-run-stream.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { useEffect, useRef, useState } from "react";
import { fetchEventStream } from "@nexus/agent-sse-client";
import { applyEvent, isFinished, parseEvent, startTurn, type LiveTurn } from "./live-turn.ts";

/** Interfejs opisuje źródło strumienia przebiegu (adres i opcjonalna funkcja `fetch` do testów). */
export interface StreamSource {
  eventsUrl: (runId: string) => string;
  fetchImpl?: typeof fetch;
}

/** Hook śledzi przebieg `runId` i zwraca odpowiedź budowaną ze zdarzeń; po zakończeniu woła `onFinished`. */
export function useRunStream(
  source: StreamSource,
  runId: string | null,
  onFinished: (turn: LiveTurn) => void,
): LiveTurn | null {
  const [turn, setTurn] = useState<LiveTurn | null>(null);
  const finished = useRef(onFinished);
  finished.current = onFinished;

  useEffect(() => {
    if (runId === null) {
      setTurn(null);
      return undefined;
    }
    let current = startTurn(runId);
    setTurn(current);
    const stop = fetchEventStream(source.eventsUrl(runId), {
      headers: {},
      ...(source.fetchImpl === undefined ? {} : { fetchImpl: source.fetchImpl }),
      onMessage: (message) => {
        current = applyEvent(current, parseEvent(message.event, message.data));
        setTurn(current);
        if (isFinished(current)) {
          stop();
          finished.current(current);
        }
      },
      onFatal: () => {
        current = { ...current, status: "failed", error: "Połączenie z przebiegiem zostało przerwane." };
        setTurn(current);
        finished.current(current);
      },
    });
    return stop;
  }, [source, runId]);

  return turn;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
