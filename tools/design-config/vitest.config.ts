// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-config/vitest.config.ts
// Responsibility:   Implements vitest.config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

/** Stała zawiera ścieżkę bezwzględną względem korzenia repozytorium (dwa poziomy nad tym plikiem). */
const source = (path: string) => fileURLToPath(new URL(`../../${path}`, import.meta.url));

export default defineConfig({
  root: source(""),
  resolve: {
    alias: {
      "@nexus/design-icons/react": source("packages/design-icons/src/react/index.ts"),
      "@nexus/design-icons/lit": source("packages/design-icons/src/lit/index.ts"),
      "@nexus/design-react": source("packages/design-react/src/index.ts"),
      "@nexus/design-lit": source("packages/design-lit/src/index.ts"),
      "@nexus/design-styles": source("packages/design-styles/src/index.ts"),
    },
  },
  test: {
    include: [
      "packages/design-*/tests/**/*.test.{ts,tsx}",
      "apps/design-*/tests/**/*.test.{ts,tsx}",
      "tools/design-*/tests/**/*.test.{ts,tsx}",
      "tests/*/design/**/*.test.{ts,tsx}",
    ],
    coverage: {
      provider: "v8",
      include: [
        "packages/design-*/src/**/*.{ts,tsx}",
        "apps/design-*/src/**/*.{ts,tsx}",
        "tools/design-*/src/**/*.{ts,tsx}",
      ],
      reporter: ["text", "json-summary"],
      thresholds: { lines: 90, functions: 90, branches: 90, statements: 90 },
    },
  },
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
