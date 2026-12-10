// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/state.test.ts
// Responsibility:   Tests state reducers.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import type { Conversation, Message } from "../src/api/types.ts";
import { inboxReducer } from "../src/state/inbox.ts";
import { EMPTY_THREAD, threadReducer } from "../src/state/thread.ts";

function conversation(id: string, at: string | null, overrides: Partial<Conversation> = {}): Conversation {
  return {
    id,
    kind: "direct",
    title: null,
    role: "member",
    state: "active",
    member_ids: [],
    last_seq: 3,
    last_read_seq: 1,
    unread_count: 2,
    last_message_at: at,
    muted_until: null,
    notify_level: "all",
    archived: false,
    closed: false,
    ...overrides,
  };
}

function message(seq: number, overrides: Partial<Message> = {}): Message {
  return {
    id: `m${String(seq)}`,
    conversation_id: "c",
    seq,
    sender_id: "u",
    client_msg_id: `k${String(seq)}`,
    kind: "text",
    body: `treść ${String(seq)}`,
    reply_to_id: null,
    mentions: [],
    created_at: "2026-12-01T10:00:00Z",
    edited_at: null,
    deleted_at: null,
    ...overrides,
  };
}

describe("inboxReducer", () => {
  const items = inboxReducer([], {
    type: "loaded",
    items: [conversation("a", "2026-12-01T10:00:00Z"), conversation("b", "2026-12-02T10:00:00Z"), conversation("c", null)],
  });

  it("porządkuje rozmowy od najnowszej wiadomości", () => {
    expect(items.map((item) => item.id)).toEqual(["b", "a", "c"]);
  });

  it("przesuwa rozmowę na górę po nowej wiadomości i liczy nieprzeczytane tylko od innych osób poza otwartą rozmową", () => {
    const last = { sender_id: "u", kind: "text", preview: "Nowa", deleted: false };
    const fromOther = inboxReducer(items, { type: "message", conversationId: "a", seq: 4, at: "2026-12-03T10:00:00Z", fromOther: true, active: false, last });
    expect(fromOther.map((item) => item.id)).toEqual(["a", "b", "c"]);
    expect(fromOther[0]?.unread_count).toBe(3);
    expect(fromOther[0]?.last_message).toEqual(last);
    const active = inboxReducer(items, { type: "message", conversationId: "a", seq: 4, at: "2026-12-03T10:00:00Z", fromOther: true, active: true, last });
    expect(active[0]?.unread_count).toBe(2);
  });

  it("zeruje licznik po odczycie i nie cofa odczytu", () => {
    const read = inboxReducer(items, { type: "read", conversationId: "a", seq: 3 });
    expect(read.find((item) => item.id === "a")?.unread_count).toBe(0);
    const older = inboxReducer(read, { type: "read", conversationId: "a", seq: 2 });
    expect(older.find((item) => item.id === "a")?.last_read_seq).toBe(3);
  });

  it("zastępuje i usuwa rozmowę", () => {
    const renamed = inboxReducer(items, { type: "upsert", conversation: conversation("a", "2026-12-01T10:00:00Z", { title: "Nowa" }) });
    expect(renamed.find((item) => item.id === "a")?.title).toBe("Nowa");
    expect(renamed).toHaveLength(3);
    expect(inboxReducer(items, { type: "remove", id: "b" }).map((item) => item.id)).toEqual(["a", "c"]);
  });
});

describe("threadReducer", () => {
  it("łączy starsze wiadomości bez powtórzeń w kolejności seq", () => {
    const loaded = threadReducer(EMPTY_THREAD, { type: "loaded", items: [message(3), message(4)], hasOlder: true });
    const older = threadReducer(loaded, { type: "older", items: [message(1), message(2), message(3)], hasOlder: false });
    expect(older.messages.map((item) => item.seq)).toEqual([1, 2, 3, 4]);
    expect(older.hasOlder).toBe(false);
  });

  it("zastępuje wysyłaną wiadomość potwierdzoną przez serwer", () => {
    const pending = threadReducer(EMPTY_THREAD, { type: "pending", clientMsgId: "k5", body: "treść 5" });
    expect(pending.pending).toEqual([{ clientMsgId: "k5", body: "treść 5", failed: false }]);
    const failed = threadReducer(pending, { type: "failed", clientMsgId: "k5" });
    expect(failed.pending[0]?.failed).toBe(true);
    const confirmed = threadReducer(failed, { type: "message", message: message(5) });
    expect(confirmed.pending).toEqual([]);
    expect(confirmed.messages.map((item) => item.seq)).toEqual([5]);
    expect(threadReducer(pending, { type: "discard", clientMsgId: "k5" }).pending).toEqual([]);
  });

  it("usuwa wiadomość u siebie, a usuniętą u wszystkich zostawia bez treści", () => {
    const loaded = threadReducer(EMPTY_THREAD, { type: "loaded", items: [message(1), message(2)], hasOlder: false });
    const mine = threadReducer(loaded, { type: "deleted", messageId: "m1", scope: "me", at: "2026-12-01T11:00:00Z" });
    expect(mine.messages.map((item) => item.id)).toEqual(["m2"]);
    const all = threadReducer(loaded, { type: "deleted", messageId: "m1", scope: "all", at: "2026-12-01T11:00:00Z" });
    expect(all.messages[0]).toMatchObject({ body: "", deleted_at: "2026-12-01T11:00:00Z" });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
