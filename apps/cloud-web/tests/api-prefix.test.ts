// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { expect, test } from "vitest";
import { API_PREFIX } from "../src/api-prefix.js";

test("prefiks API jest wersjonowany i należy do składnika Cloud", () => {
  expect(API_PREFIX).toBe("/api/cloud/v1");
});
