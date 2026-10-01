import { defineConfig } from 'vitest/config';
import swc from 'unplugin-swc';

// DI NestJS opiera się na metadanych typów konstruktorów (emitDecoratorMetadata) — esbuild ich nie emituje, SWC tak.
export default defineConfig({
  plugins: [swc.vite({ jsc: { transform: { legacyDecorator: true, decoratorMetadata: true } } })],
  test: {
    include: ['test/**/*.test.ts', 'src/**/*.test.ts'],
    globalSetup: ['test/global-setup.ts'],
    testTimeout: 30_000,
    hookTimeout: 180_000,
    pool: 'forks',
    coverage: {
      provider: 'v8',
      include: ['src/**/*.ts'],
      exclude: [
        'src/**/*.test.ts',
        // Punkty wejścia procesów (serwer, CronJob) — logika w usługach objętych testami.
        'src/main.ts',
        'src/sync-main.ts',
        'src/purge-deleted-accounts.ts',
        'src/openapi.ts',
        'src/sync/protocol/generated/**',
      ],
      reporter: ['text', 'lcov', 'json-summary'],
      thresholds: { lines: 95, branches: 95, functions: 95, statements: 95 },
    },
  },
});
