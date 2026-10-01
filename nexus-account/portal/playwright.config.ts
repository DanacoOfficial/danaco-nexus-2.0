import { defineConfig, devices } from '@playwright/test';

export const PORTAL_URL = 'http://localhost:4173';

/**
 * E2E portalu na pełnym stosie: PostgreSQL, Redis i Mailpit w kontenerach, usługa nexus-account
 * z `service/dist` i portal z `vite preview` (proxy `/v1` → usługa). Stos uruchamia global-setup.
 */
export default defineConfig({
  testDir: 'test/e2e',
  globalSetup: './test/e2e/global-setup.ts',
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: PORTAL_URL,
    trace: 'retain-on-failure',
    locale: 'pl-PL',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
