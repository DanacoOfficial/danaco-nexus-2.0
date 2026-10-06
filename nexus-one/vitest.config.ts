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
      ],
      reporter: ['text', 'json-summary'],
      thresholds: { lines: 95, branches: 95, functions: 95, statements: 95 },
    },
  },
});
