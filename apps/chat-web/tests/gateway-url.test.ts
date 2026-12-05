// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/gateway-url.test.ts
// Responsibility:   Implements gateway-url.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, it } from "vitest";
import { gatewayUrl } from "../src/gateway-url.ts";

it("używa wss dla https i ws dla http", () => {
  expect(gatewayUrl({ protocol: "https:", host: "chat.danaco-nexus.pl" })).toBe(
    "wss://chat.danaco-nexus.pl/api/chat/v1/ws",
  );
  expect(gatewayUrl({ protocol: "http:", host: "localhost:5173" })).toBe("ws://localhost:5173/api/chat/v1/ws");
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
