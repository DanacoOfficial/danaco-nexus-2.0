import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const source = (path: string) => fileURLToPath(new URL(path, import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      "@nexus/design-icons/react": source("packages/icons/src/react/index.ts"),
      "@nexus/design-icons/lit": source("packages/icons/src/lit/index.ts"),
      "@nexus/design-react": source("packages/react/src/index.ts"),
      "@nexus/design-lit": source("packages/lit/src/index.ts"),
      "@nexus/design-styles": source("packages/styles/src/index.ts"),
    },
  },
  test: {
    include: [
      "packages/*/tests/**/*.test.{ts,tsx}",
      "apps/*/tests/**/*.test.{ts,tsx}",
      "tools/*/tests/**/*.test.{ts,tsx}",
      "tests/**/*.test.{ts,tsx}",
    ],
    coverage: {
      provider: "v8",
      include: [
        "packages/*/src/**/*.{ts,tsx}",
        "apps/*/src/**/*.{ts,tsx}",
        "tools/*/src/**/*.{ts,tsx}",
      ],
      reporter: ["text", "json-summary"],
      thresholds: { lines: 90, functions: 90, branches: 90, statements: 90 },
    },
  },
});
