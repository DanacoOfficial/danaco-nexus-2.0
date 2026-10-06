import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  base: "/zaloguj/",
  plugins: [react()],
  build: { outDir: "dist" },
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.tsx"],
    coverage: { provider: "v8", include: ["src/**/*.tsx"], exclude: ["src/main.tsx"] },
  },
});
