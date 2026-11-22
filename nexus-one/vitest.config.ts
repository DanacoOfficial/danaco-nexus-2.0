// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    projects: ['apps/sync-server'],
    coverage: {
      provider: 'v8',
      include: ['apps/sync-server/src/**/*.ts'],
      exclude: ['apps/sync-server/src/**/*.test.ts', 'apps/sync-server/src/main.ts'],
      reporter: ['text', 'json-summary'],
      thresholds: { lines: 95, branches: 95, functions: 95, statements: 95 },
    },
  },
});
