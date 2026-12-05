// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/protocol/reconnect.test.ts
// Responsibility:   Implements reconnect.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { reconnectDelay } from "../../src/protocol/index.ts";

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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
