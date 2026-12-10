// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/thread.ts
// Responsibility:   Implements thread.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Message } from "../api/types.ts";

/** Interfejs opisuje wiadomość wysyłaną albo niewysłaną z tego urządzenia. */
export interface PendingMessage {
  clientMsgId: string;
  body: string;
  failed: boolean;
}

/** Interfejs opisuje stan wątku rozmowy. */
export interface ThreadState {
  messages: Message[];
  pending: PendingMessage[];
  hasOlder: boolean;
}

/** Typ opisuje zmianę stanu wątku. */
export type ThreadAction =
  | { type: "loaded"; items: Message[]; hasOlder: boolean }
  | { type: "older"; items: Message[]; hasOlder: boolean }
  | { type: "message"; message: Message }
  | { type: "deleted"; messageId: string; scope: "me" | "all"; at: string }
  | { type: "pending"; clientMsgId: string; body: string }
  | { type: "failed"; clientMsgId: string }
  | { type: "discard"; clientMsgId: string };

export const EMPTY_THREAD: ThreadState = { messages: [], pending: [], hasOlder: false };

function bySeq(items: Message[]): Message[] {
  const unique = new Map(items.map((item) => [item.id, item]));
  return [...unique.values()].sort((left, right) => left.seq - right.seq);
}

function withMessage(state: ThreadState, message: Message): ThreadState {
  return {
    ...state,
    messages: bySeq([...state.messages, message]),
    pending: state.pending.filter((item) => item.clientMsgId !== message.client_msg_id),
  };
}

function withoutMessage(state: ThreadState, messageId: string, scope: "me" | "all", at: string): ThreadState {
  if (scope === "me") return { ...state, messages: state.messages.filter((item) => item.id !== messageId) };
  return {
    ...state,
    messages: state.messages.map((item) => (item.id === messageId ? { ...item, body: "", deleted_at: at } : item)),
  };
}

/** Funkcja wylicza nowy stan wątku; wiadomości są uporządkowane według `seq` bez powtórzeń. */
export function threadReducer(state: ThreadState, action: ThreadAction): ThreadState {
  switch (action.type) {
    case "loaded":
      return { ...state, messages: bySeq(action.items), hasOlder: action.hasOlder };
    case "older":
      return { ...state, messages: bySeq([...action.items, ...state.messages]), hasOlder: action.hasOlder };
    case "message":
      return withMessage(state, action.message);
    case "deleted":
      return withoutMessage(state, action.messageId, action.scope, action.at);
    case "pending":
      return { ...state, pending: [...state.pending, { clientMsgId: action.clientMsgId, body: action.body, failed: false }] };
    case "failed":
      return {
        ...state,
        pending: state.pending.map((item) => (item.clientMsgId === action.clientMsgId ? { ...item, failed: true } : item)),
      };
    case "discard":
      return { ...state, pending: state.pending.filter((item) => item.clientMsgId !== action.clientMsgId) };
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
