import { describe, expect, it } from "vitest";

import { PREFERENCES_STORAGE_KEY } from "../src/index";

describe("preferences-client", () => {
  it("udostępnia klucz lokalnej kopii preferencji", () => {
    expect(PREFERENCES_STORAGE_KEY).toBe("nexus:preferences");
  });
});
