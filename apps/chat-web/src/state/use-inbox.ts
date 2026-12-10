// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/use-inbox.ts
// Responsibility:   Implements use-inbox.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useReducer, useState, type Dispatch } from "react";
import type { ChatApi } from "../api/client.ts";
import { ApiError } from "../api/problem.ts";
import type { Conversation, Message } from "../api/types.ts";
import type { EventFrame } from "../protocol/frames.ts";
import { useFrames, useLive, useLiveStatus } from "../live/use-live.ts";
import { inboxReducer, type InboxAction } from "./inbox.ts";

/** Typ opisuje stan wczytywania listy rozmów. */
export type LoadState = "loading" | "ready" | "error";

/** Interfejs opisuje listę rozmów z operacjami odświeżania. */
export interface Inbox {
  items: Conversation[];
  state: LoadState;
  reload: () => Promise<void>;
  refresh: (id: string) => Promise<void>;
  dispatch: Dispatch<InboxAction>;
}

const MEMBERSHIP_KINDS = new Set(["member.added", "member.removed", "conversation.updated"]);

interface EventContext {
  me: string | undefined;
  activeId: string | undefined;
  known: (id: string) => boolean;
  refresh: (id: string) => Promise<void>;
  dispatch: Dispatch<InboxAction>;
}

function applyEvent(data: EventFrame["data"], context: EventContext): void {
  const { kind, conversation_id: conversationId } = data;
  if (MEMBERSHIP_KINDS.has(kind) || (kind === "message.sent" && !context.known(conversationId))) {
    void context.refresh(conversationId);
  } else if (kind === "message.sent") {
    const message = data.payload as Message;
    context.dispatch({
      type: "message",
      conversationId,
      seq: message.seq,
      at: message.created_at,
      fromOther: message.sender_id !== context.me,
      active: conversationId === context.activeId,
      last: { sender_id: message.sender_id, kind: message.kind, preview: message.body.slice(0, 140), deleted: false },
    });
  } else if (kind === "receipt.updated") {
    const receipt = data.payload as { user_id: string; last_read_seq: number };
    if (receipt.user_id === context.me) context.dispatch({ type: "read", conversationId, seq: receipt.last_read_seq });
  }
}

/** Hook wczytuje listę rozmów i utrzymuje ją na bieżąco ze zdarzeń brokera. */
export function useInbox(api: ChatApi, me: string | undefined, activeId: string | undefined): Inbox {
  const [items, dispatch] = useReducer(inboxReducer, []);
  const [state, setState] = useState<LoadState>("loading");
  const hub = useLive();
  const { resyncRequired } = useLiveStatus();
  const reload = useCallback(async () => {
    try {
      dispatch({ type: "loaded", items: (await api.conversations()).items });
      setState("ready");
      hub.resynced();
    } catch {
      setState("error");
    }
  }, [api, hub]);
  const refresh = useCallback(
    async (id: string) => {
      try {
        dispatch({ type: "upsert", conversation: await api.conversation(id) });
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) dispatch({ type: "remove", id });
      }
    },
    [api],
  );
  useEffect(() => {
    void reload();
  }, [reload]);
  useEffect(() => {
    if (resyncRequired) void reload();
  }, [resyncRequired, reload]);
  useFrames((frame) => {
    if (frame.type !== "event") return;
    applyEvent(frame.data, { me, activeId, known: (id) => items.some((item) => item.id === id), refresh, dispatch });
  });
  return { items, state, reload, refresh, dispatch };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
