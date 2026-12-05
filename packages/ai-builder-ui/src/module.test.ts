// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-builder-ui/src/module.test.ts
// Responsibility:   Implements module.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, test } from "vitest";

import { builderModule } from "./index.ts";

test("moduł wskazuje prefiks API i zakres tokenu składnika", () => {
  expect(builderModule.apiPrefix).toBe("/api/builder/v1");
  expect(builderModule.requiredScope).toBe("nexus.builder");
});

test("ścieżka modułu w powłoce zaczyna się od identyfikatora", () => {
  expect(builderModule.basePath).toBe(`/${builderModule.id}`);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
