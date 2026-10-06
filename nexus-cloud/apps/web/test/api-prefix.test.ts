import { expect, test } from "vitest";
import { API_PREFIX } from "../src/api-prefix.js";

test("prefiks API jest wersjonowany i należy do składnika Cloud", () => {
  expect(API_PREFIX).toBe("/api/cloud/v1");
});
