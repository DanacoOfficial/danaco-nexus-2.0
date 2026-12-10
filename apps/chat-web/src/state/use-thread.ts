// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/use-thread.ts
// Responsibility:   Implements use-thread.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useReducer, useState, type Dispatch } from "react";
import type { ChatApi } from "../api/client.ts";
import type { Message } from "../api/types.ts";
import { useFrames, useLiveStatus } from "../live/use-live.ts";
import type { EventFrame } from "../protocol/frames.ts";
import { EMPTY_THREAD, threadReducer, type ThreadAction, type ThreadState } from "./thread.ts";

/** Strona historii ma tyle wiadomości. */
export const PAGE_SIZE = 50;

/** Interfejs opisuje wątek rozmowy z operacjami na wiadomościach. */
export interface Thread extends ThreadState {
  loading: boolean;
  failed: boolean;
  /** Pole przypisuje kontom ostatni przeczytany `seq` z potwierdzeń odczytu. */
  readBy: ReadonlyMap<string, number>;
  loadOlder: () => Promise<void>;
  send: (text: string) => Promise<void>;
  retry: (clientMsgId: string) => Promise<void>;
  discard: (clientMsgId: string) => void;
  edit: (messageId: string, text: string) => Promise<void>;
  remove: (messageId: string, scope: "me" | "all") => Promise<void>;
}

function applyEvent(
  data: EventFrame["data"],
  dispatch: Dispatch<ThreadAction>,
  setReadBy: Dispatch<(previous: ReadonlyMap<string, number>) => ReadonlyMap<string, number>>,
): void {
  if (data.kind === "message.sent" || data.kind === "message.edited") {
    dispatch({ type: "message", message: data.payload as Message });
  } else if (data.kind === "message.deleted") {
    const payload = data.payload as { message_id: string; scope: "me" | "all" };
    dispatch({ type: "deleted", messageId: payload.message_id, scope: payload.scope, at: new Date().toISOString() });
  } else if (data.kind === "receipt.updated") {
    const receipt = data.payload as { user_id: string; last_read_seq: number };
    setReadBy((previous) => new Map(previous).set(receipt.user_id, receipt.last_read_seq));
  }
}

function useHistory(api: ChatApi, conversationId: string, dispatch: Dispatch<ThreadAction>) {
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const reload = useCallback(async () => {
    try {
      const page = await api.history(conversationId, { limit: PAGE_SIZE });
      const first = page.items[0];
      dispatch({ type: "loaded", items: page.items, hasOlder: first !== undefined && first.seq > 1 && page.items.length === PAGE_SIZE });
      setFailed(false);
    } catch {
      setFailed(true);
    } finally {
      setLoading(false);
    }
  }, [api, conversationId, dispatch]);
  return { loading, failed, reload };
}

/** Hook wczytuje historię rozmowy, wysyła wiadomości i stosuje zdarzenia brokera tej rozmowy. */
export function useThread(api: ChatApi, conversationId: string): Thread {
  const [state, dispatch] = useReducer(threadReducer, EMPTY_THREAD);
  const [readBy, setReadBy] = useState<ReadonlyMap<string, number>>(new Map());
  const { loading, failed, reload } = useHistory(api, conversationId, dispatch);
  const { resyncRequired } = useLiveStatus();
  useEffect(() => {
    void reload();
  }, [reload]);
  useEffect(() => {
    if (resyncRequired) void reload();
  }, [resyncRequired, reload]);
  useFrames((frame) => {
    if (frame.type === "event" && frame.data.conversation_id === conversationId) applyEvent(frame.data, dispatch, setReadBy);
  });
  const deliver = useCallback(
    async (clientMsgId: string, text: string) => {
      try {
        dispatch({ type: "message", message: await api.send(conversationId, clientMsgId, text) });
      } catch (error) {
        dispatch({ type: "failed", clientMsgId });
        throw error;
      }
    },
    [api, conversationId],
  );
  const operations = useThreadOperations(api, state, dispatch, deliver);
  return { ...state, loading, failed, readBy, ...operations };
}

function useThreadOperations(
  api: ChatApi,
  state: ThreadState,
  dispatch: Dispatch<ThreadAction>,
  deliver: (clientMsgId: string, text: string) => Promise<void>,
) {
  const first = state.messages[0];
  const conversationId = first?.conversation_id;
  const loadOlder = useCallback(async () => {
    if (first === undefined || conversationId === undefined) return;
    const page = await api.history(conversationId, { before: first.seq, limit: PAGE_SIZE });
    dispatch({ type: "older", items: page.items, hasOlder: page.items.length === PAGE_SIZE });
  }, [api, conversationId, dispatch, first]);
  const send = useCallback(
    async (text: string) => {
      const clientMsgId = crypto.randomUUID();
      dispatch({ type: "pending", clientMsgId, body: text });
      await deliver(clientMsgId, text);
    },
    [deliver, dispatch],
  );
  const retry = useCallback(
    async (clientMsgId: string) => {
      const item = state.pending.find((pending) => pending.clientMsgId === clientMsgId);
      if (item !== undefined) await deliver(clientMsgId, item.body);
    },
    [deliver, state.pending],
  );
  const discard = useCallback((clientMsgId: string) => dispatch({ type: "discard", clientMsgId }), [dispatch]);
  const edit = useCallback(
    async (messageId: string, text: string) => dispatch({ type: "message", message: await api.edit(messageId, text) }),
    [api, dispatch],
  );
  const remove = useCallback(
    async (messageId: string, scope: "me" | "all") => {
      await api.remove(messageId, scope);
      dispatch({ type: "deleted", messageId, scope, at: new Date().toISOString() });
    },
    [api, dispatch],
  );
  return { loadOlder, send, retry, discard, edit, remove };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
