import { describe, expect, it } from "vitest";
import { reconnectDelay } from "../src/index.ts";

describe("reconnectDelay", () => {
  it("po restarcie procesu wraca w ciągu 2 s", () => {
    expect(reconnectDelay(1012, 5, () => 0)).toBe(0);
    expect(reconnectDelay(1012, 5, () => 0.5)).toBe(1000);
  });

  it("rośnie wykładniczo z rozrzutem od połowy do pełnej wartości", () => {
    expect(reconnectDelay(1006, 0, () => 0)).toBe(500);
    expect(reconnectDelay(1006, 0, () => 1)).toBe(1000);
    expect(reconnectDelay(1006, 2, () => 1)).toBe(4000);
  });

  it("nie przekracza 30 s", () => {
    expect(reconnectDelay(1006, 20, () => 1)).toBe(30_000);
  });
});
