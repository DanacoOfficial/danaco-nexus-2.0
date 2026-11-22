// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { expect, it } from "vitest";
import { statusLabel } from "../src/connection-status.ts";

it("opisuje każdy stan połączenia po polsku", () => {
  expect(statusLabel("connecting")).toBe("Łączenie z czatem…");
  expect(statusLabel("open")).toBe("Połączono");
  expect(statusLabel("closed")).toBe("Brak połączenia z czatem");
});
