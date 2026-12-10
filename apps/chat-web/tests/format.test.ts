// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/format.test.ts
// Responsibility:   Tests format and route.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import type { Conversation } from "../src/api/types.ts";
import { conversationTitle, personLabel, shortTime } from "../src/format.ts";
import { parseRoute, routeHash } from "../src/route.ts";

const ID = "11111111-1111-4111-8111-111111111111";
const NAMES = new Map([["bbbb0000-x", "Jan Kowalski"]]);

describe("format", () => {
  it("podaje godzinę dla dzisiejszej daty i dzień dla starszej", () => {
    const now = new Date("2026-12-10T15:00:00");
    expect(shortTime("2026-12-10T09:05:00", now)).toBe("09:05");
    expect(shortTime("2026-12-01T09:05:00", now)).toBe("1 gru");
    expect(shortTime(null, now)).toBe("");
  });

  it("nazywa osoby i rozmowy", () => {
    expect(personLabel("me", "me", NAMES)).toBe("Ty");
    expect(personLabel("bbbb0000-x", "me", NAMES)).toBe("Jan Kowalski");
    expect(personLabel("cccc0000-y", "me", NAMES)).toBe("Osoba cccc0000");
    const direct = { kind: "direct", title: null, member_ids: ["me", "bbbb0000-x"] } as unknown as Conversation;
    expect(conversationTitle(direct, "me", NAMES)).toBe("Jan Kowalski");
    const group = { kind: "group", title: null, member_ids: [] } as unknown as Conversation;
    expect(conversationTitle(group, "me", NAMES)).toBe("Grupa bez nazwy");
  });
});

describe("route", () => {
  it("odczytuje i buduje fragmenty adresu widoków", () => {
    expect(parseRoute("")).toEqual({ view: "inbox" });
    expect(parseRoute("#/settings")).toEqual({ view: "settings" });
    expect(parseRoute(`#/c/${ID}`)).toEqual({ view: "conversation", id: ID, seq: undefined });
    expect(parseRoute(`#/c/${ID}?seq=42`)).toEqual({ view: "conversation", id: ID, seq: 42 });
    expect(parseRoute("#/c/nie-uuid")).toEqual({ view: "inbox" });
    expect(routeHash({ view: "conversation", id: ID, seq: 42 })).toBe(`#/c/${ID}`);
    expect(routeHash({ view: "settings" })).toBe("#/settings");
    expect(routeHash({ view: "inbox" })).toBe("#/");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
