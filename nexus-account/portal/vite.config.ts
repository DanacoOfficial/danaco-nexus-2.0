import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { searchForWorkspaceRoot } from 'vite';
import { fileURLToPath } from 'node:url';

const designSystem = fileURLToPath(new URL('../../nexus-design-system', import.meta.url));

/**
 * Portal jest serwowany z tego samego originu co API (Nginx: `/v1` → nexus-account) — ciasteczka
 * `__Host-` i SameSite=Strict działają bez CORS. W trybie deweloperskim ten sam układ daje proxy Vite.
 */
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Dowiązany @nexus/react ma własną kopię React w swoim repozytorium — portal musi użyć jednej.
  resolve: { dedupe: ['react', 'react-dom', 'react/jsx-runtime'] },
  server: {
    port: 5173,
    // Pakiety design systemu są dowiązane z sąsiedniego repozytorium (link:) — poza katalogiem projektu.
    fs: { allow: [searchForWorkspaceRoot(process.cwd()), designSystem] },
    proxy: {
      '/v1': process.env.ACCOUNT_API_URL ?? 'http://127.0.0.1:8080',
      '/.well-known': process.env.ACCOUNT_API_URL ?? 'http://127.0.0.1:8080',
    },
  },
  build: { sourcemap: true, target: 'es2023' },
  test: {
    environment: 'jsdom',
    // HTTPS: ciasteczka `__Host-` wymagają atrybutu Secure, jak w produkcji.
    environmentOptions: { jsdom: { url: 'https://portal.test/' } },
    include: ['test/unit/**/*.test.tsx', 'test/unit/**/*.test.ts'],
    setupFiles: ['test/unit/setup.ts'],
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/main.tsx', 'src/**/*.d.ts'],
      reporter: ['text', 'lcov', 'json-summary'],
      thresholds: { lines: 95, branches: 95, functions: 95, statements: 95 },
    },
  },
});
