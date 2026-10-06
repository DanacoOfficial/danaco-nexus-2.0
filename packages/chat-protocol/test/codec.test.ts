import { describe, expect, it } from "vitest";
import { ProtocolError, decodeFrame } from "../src/index.ts";

describe("decodeFrame", () => {
  it("zwraca ramkę serwera o znanym typie", () => {
    const text = JSON.stringify({
      v: 1,
      type: "ack",
      id: "1",
      data: { client_msg_id: "m", message_id: "x", seq: 3 },
    });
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
    ["typ wysyłany tylko przez klienta", JSON.stringify({ v: 1, type: "hello", data: {} })],
    ["typ niebędący tekstem", JSON.stringify({ v: 1, type: 5, data: {} })],
    ["brak danych", JSON.stringify({ v: 1, type: "pong" })],
  ])("odrzuca: %s", (_, text) => {
    expect(() => decodeFrame(text)).toThrow(ProtocolError);
  });
});
