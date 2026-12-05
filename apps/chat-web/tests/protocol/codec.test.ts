// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/protocol/codec.test.ts
// Responsibility:   Implements codec.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { MAX_CLIENT_FRAME_BYTES, ProtocolError, decodeFrame, encodeFrame, type ClientFrame } from "../../src/protocol/index.ts";

const ping: ClientFrame = { v: 1, type: "ping", data: {} };

describe("encodeFrame", () => {
  it("serializuje ramkę do jednego obiektu JSON", () => {
    expect(JSON.parse(encodeFrame(ping))).toEqual(ping);
  });

  it("odrzuca ramkę większą niż 64 KiB", () => {
    const send: ClientFrame = {
      v: 1,
      type: "send",
      data: { conversation_id: "c", client_msg_id: "m", body: "x".repeat(MAX_CLIENT_FRAME_BYTES) },
    };
    expect(() => encodeFrame(send)).toThrow(ProtocolError);
  });

  it("liczy rozmiar w bajtach UTF-8, nie w znakach", () => {
    const body = "ą".repeat(MAX_CLIENT_FRAME_BYTES / 2);
    const send: ClientFrame = { v: 1, type: "send", data: { conversation_id: "c", client_msg_id: "m", body } };
    expect(() => encodeFrame(send)).toThrow(ProtocolError);
  });
});

describe("decodeFrame", () => {
  it("zwraca ramkę serwera o znanym typie", () => {
    const text = JSON.stringify({ v: 1, type: "ack", id: "1", data: { client_msg_id: "m", message_id: "x", seq: 3 } });
    expect(decodeFrame(text).type).toBe("ack");
  });

  it("przyjmuje ramkę typing, wspólną dla obu kierunków", () => {
    const text = JSON.stringify({ v: 1, type: "typing", data: { conversation_id: "c", state: "x" } });
    expect(decodeFrame(text).type).toBe("typing");
  });

  it.each([
    ["tekst niebędący JSON", "{"],
    ["wartość niebędąca obiektem", "[1]"],
    ["inna wersja protokołu", JSON.stringify({ v: 2, type: "pong", data: {} })],
    ["nieznany typ", JSON.stringify({ v: 1, type: "hello", data: {} })],
    ["typ niebędący tekstem", JSON.stringify({ v: 1, type: 5, data: {} })],
    ["brak danych", JSON.stringify({ v: 1, type: "pong" })],
  ])("odrzuca: %s", (_, text) => {
    expect(() => decodeFrame(text)).toThrow(ProtocolError);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
