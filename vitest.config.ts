import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    include: ["packages/**/*.test.ts", "apps/**/*.test.ts"],
    exclude: ["**/node_modules/**", "**/dist/**"],
    coverage: { include: ["packages/**/src/**/*.ts", "apps/**/src/**/*.ts"] },
  },
});
