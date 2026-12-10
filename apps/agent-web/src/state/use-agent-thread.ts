// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/state/use-agent-thread.ts
// Responsibility:   Implements use-agent-thread.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { useCallback, useEffect, useState } from "react";
import { newIdempotencyKey, type AgentApi } from "../api/client.ts";
import { messageOf } from "../api/problem.ts";
import type { ConversationDetail, HistoryItem } from "../api/types.ts";

/** Interfejs opisuje stan otwartej rozmowy z agentem. */
export interface AgentThread {
  detail: ConversationDetail | null;
  items: HistoryItem[];
  olderCursor: number | null;
  runId: string | null;
  /** Pole zawiera polecenie wysłane w tej sesji, którego historia jeszcze nie pokazuje. */
  pending: string | null;
  error: string | null;
  send: (text: string) => Promise<void>;
  stop: () => Promise<void>;
  loadOlder: () => Promise<void>;
  /** Funkcja kończy śledzenie przebiegu i wczytuje historię z odpowiedzią agenta. */
  settle: () => Promise<void>;
}

interface ThreadData {
  detail: ConversationDetail | null;
  items: HistoryItem[];
  olderCursor: number | null;
  reload: () => Promise<ConversationDetail>;
  loadOlder: () => Promise<void>;
}

/** Hook wczytuje szczegóły i historię rozmowy oraz kolejne starsze strony. */
function useThreadData(api: AgentApi, id: string): ThreadData {
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [olderCursor, setOlderCursor] = useState<number | null>(null);
  const reload = useCallback(async () => {
    const [nextDetail, page] = await Promise.all([api.conversation(id), api.history(id)]);
    setDetail(nextDetail);
    setItems(page.items);
    setOlderCursor(page.next_before_id);
    return nextDetail;
  }, [api, id]);
  const loadOlder = useCallback(async () => {
    if (olderCursor === null) return;
    const page = await api.history(id, olderCursor);
    setItems((current) => [...page.items, ...current]);
    setOlderCursor(page.next_before_id);
  }, [api, id, olderCursor]);
  return { detail, items, olderCursor, reload, loadOlder };
}

/** Hook wczytuje rozmowę `id` i obsługuje wysyłkę poleceń, dopiski i zatrzymanie przebiegu. */
export function useAgentThread(api: AgentApi, id: string, onChanged: () => void): AgentThread {
  const { detail, items, olderCursor, reload, loadOlder } = useThreadData(api, id);
  const [runId, setRunId] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setRunId(null);
    setPending(null);
    setError(null);
    reload()
      .then((loaded) => setRunId(loaded.active_run?.id ?? null))
      .catch((failure: unknown) => setError(messageOf(failure)));
  }, [reload]);

  const send = useCallback(
    async (text: string) => {
      setError(null);
      setPending(text);
      try {
        const accepted = await api.startRun(id, text, newIdempotencyKey());
        setRunId(accepted.run_id);
        onChanged();
      } catch (failure) {
        setPending(null);
        setError(messageOf(failure));
      }
    },
    [api, id, onChanged],
  );

  const stop = useCallback(async () => {
    if (runId === null) return;
    try {
      await api.cancel(runId);
    } catch (failure) {
      setError(messageOf(failure));
    }
  }, [api, runId]);

  const settle = useCallback(async () => {
    setRunId(null);
    setPending(null);
    onChanged();
    await reload().catch((failure: unknown) => setError(messageOf(failure)));
  }, [reload, onChanged]);

  return { detail, items, olderCursor, runId, pending, error, send, stop, loadOlder, settle };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
