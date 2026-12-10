// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/inbox.ts
// Responsibility:   Implements inbox.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Conversation, LastMessage } from "../api/types.ts";

/** Typ opisuje zmianę listy rozmów. */
export type InboxAction =
  | { type: "loaded"; items: Conversation[] }
  | { type: "upsert"; conversation: Conversation }
  | { type: "remove"; id: string }
  | { type: "message"; conversationId: string; seq: number; at: string; fromOther: boolean; active: boolean; last: LastMessage }
  | { type: "read"; conversationId: string; seq: number };

function newestFirst(left: Conversation, right: Conversation): number {
  const a = left.last_message_at ?? "";
  const b = right.last_message_at ?? "";
  if (a !== b) return a < b ? 1 : -1;
  return left.id < right.id ? -1 : 1;
}

function sorted(items: Conversation[]): Conversation[] {
  return [...items].sort(newestFirst);
}

function replace(items: Conversation[], id: string, change: (item: Conversation) => Conversation): Conversation[] {
  return sorted(items.map((item) => (item.id === id ? change(item) : item)));
}

/** Funkcja wylicza nową listę rozmów; rozmowy są uporządkowane od najnowszej wiadomości. */
export function inboxReducer(items: Conversation[], action: InboxAction): Conversation[] {
  switch (action.type) {
    case "loaded":
      return sorted(action.items);
    case "upsert":
      return sorted([...items.filter((item) => item.id !== action.conversation.id), action.conversation]);
    case "remove":
      return items.filter((item) => item.id !== action.id);
    case "message":
      return replace(items, action.conversationId, (item) => ({
        ...item,
        last_seq: Math.max(item.last_seq, action.seq),
        last_message_at: action.at,
        last_message: action.last,
        unread_count: action.fromOther && !action.active ? item.unread_count + 1 : item.unread_count,
      }));
    case "read":
      return replace(items, action.conversationId, (item) => ({
        ...item,
        last_read_seq: Math.max(item.last_read_seq, action.seq),
        unread_count: Math.max(0, item.last_seq - Math.max(item.last_read_seq, action.seq)),
      }));
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
