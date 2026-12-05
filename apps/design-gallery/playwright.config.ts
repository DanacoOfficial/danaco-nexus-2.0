// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/playwright.config.ts
// Responsibility:   Implements playwright.config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { defineConfig, devices } from "@playwright/test";

const PORT = 4173;
const DOCS_PORT = 4174;

export default defineConfig({
  testDir: "tests",
  fullyParallel: true,
  reporter: [["list"]],
  snapshotPathTemplate: "{testDir}/visual/snapshots/{arg}{ext}",
  expect: { toHaveScreenshot: { maxDiffPixelRatio: 0.001, animations: "disabled" } },
  use: {
    baseURL: `http://127.0.0.1:${String(PORT)}`,
    ...devices["Desktop Chrome"],
  },
  projects: [
    { name: "e2e", testIgnore: "visual/**" },
    { name: "visual", testMatch: "visual/**/*.spec.ts" },
  ],
  webServer: [
    {
      command: `pnpm run build && pnpm exec vite preview --host 127.0.0.1 --port ${String(PORT)} --strictPort`,
      url: `http://127.0.0.1:${String(PORT)}`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: `pnpm --filter @nexus/design-docs build && pnpm exec vite preview --outDir ../design-docs/dist --host 127.0.0.1 --port ${String(DOCS_PORT)} --strictPort`,
      url: `http://127.0.0.1:${String(DOCS_PORT)}`,
      reuseExistingServer: false,
      timeout: 180_000,
    },
  ],
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
