import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: 'tests',
  snapshotPathTemplate: '{testDir}/__screenshots__/{arg}{ext}',
  fullyParallel: true,
  reporter: [['list']],
  use: {
    baseURL: 'http://localhost:5199',
    // Zrzuty wykonywane są w stanie końcowym: bez animacji (tokeny ruchu zerowane przez reduced-motion).
    reducedMotion: 'reduce',
    viewport: { width: 1000, height: 1400 },
    deviceScaleFactor: 1,
    launchOptions: { channel: 'chromium' },
  },
  expect: { toHaveScreenshot: { maxDiffPixels: 0 } },
  webServer: {
    command: 'pnpm exec vite build && pnpm exec vite preview',
    url: 'http://localhost:5199/lit.html',
    // Zawsze świeża budowa: ponowne użycie serwera testowałoby nieaktualny kod.
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
