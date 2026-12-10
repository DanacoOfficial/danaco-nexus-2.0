// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/tests/connection-status.test.ts
// Responsibility:   Tests connection-status.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, it } from "vitest";
import { connectionMessage } from "../src/connection-status.ts";

it("nie pokazuje komunikatu przy otwartym połączeniu", () => {
  expect(connectionMessage({ state: "open", closeCode: undefined, resyncRequired: false })).toBeUndefined();
});

it("opisuje łączenie, brak połączenia, wygasłą sesję i blokadę konta", () => {
  const base = { resyncRequired: false };
  expect(connectionMessage({ ...base, state: "connecting", closeCode: undefined })).toBe("Łączenie z czatem…");
  expect(connectionMessage({ ...base, state: "closed", closeCode: 1006 })).toContain("Brak połączenia z czatem");
  expect(connectionMessage({ ...base, state: "closed", closeCode: 4401 })).toBe("Sesja wygasła. Zaloguj się ponownie.");
  expect(connectionMessage({ ...base, state: "closed", closeCode: 4403 })).toContain("zablokowany dostęp");
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
