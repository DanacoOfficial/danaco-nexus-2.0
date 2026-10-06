import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    projects: ["apps/home-web", "apps/home-login", "packages/preferences-client"],
  },
});
