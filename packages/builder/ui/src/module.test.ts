import { expect, test } from "vitest";

import { builderModule } from "./index.ts";

test("moduł wskazuje prefiks API i zakres tokenu składnika", () => {
  expect(builderModule.apiPrefix).toBe("/api/builder/v1");
  expect(builderModule.requiredScope).toBe("nexus.builder");
});

test("ścieżka modułu w powłoce zaczyna się od identyfikatora", () => {
  expect(builderModule.basePath).toBe(`/${builderModule.id}`);
});
