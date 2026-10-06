import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    projects: ['apps/sync-server'],
    coverage: {
      provider: 'v8',
      include: ['apps/sync-server/src/**/*.ts'],
      exclude: [
        'apps/sync-server/src/**/*.test.ts',
        'apps/sync-server/src/main.ts',
        'apps/sync-server/src/sync-main.ts',
        'apps/sync-server/src/purge-deleted-accounts.ts',
        'apps/sync-server/src/openapi.ts',
        'apps/sync-server/src/sync/protocol/generated/**',
      ],
      reporter: ['text', 'json-summary'],
      thresholds: { lines: 95, branches: 95, functions: 95, statements: 95 },
    },
  },
});
