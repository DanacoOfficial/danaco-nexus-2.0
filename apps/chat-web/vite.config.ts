// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/vite.config.ts
// Responsibility:   Implements vite.config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

const appDir = dirname(fileURLToPath(import.meta.url));
const iconsDir = resolve(appDir, "../../packages/design-brand/dist/icons/app");
const themeBootFile = resolve(appDir, "../../packages/design-shell/dist/theme-boot.js");

/** Serwer deweloperski przekazuje trasy API pod ten adres BFF; bez zmiennej proxy jest wyłączone. */
const API_ORIGIN = process.env["DANACO_NEXUS_2_CHAT_API_ORIGIN"];

/** Plugin Vite dołącza do wyniku budowy ikony aplikacji i skrypt motywu z pakietów systemu wyglądu. */
function shellAssets(): Plugin {
  return {
    name: "shell-assets",
    configureServer(server) {
      server.middlewares.use("/theme-boot.js", (_request, response) => {
        response.setHeader("Content-Type", "text/javascript");
        response.end(readFileSync(themeBootFile));
      });
    },
    generateBundle() {
      for (const name of readdirSync(iconsDir)) {
        this.emitFile({ type: "asset", fileName: `brand/icons/app/${name}`, source: readFileSync(join(iconsDir, name)) });
      }
      this.emitFile({ type: "asset", fileName: "theme-boot.js", source: readFileSync(themeBootFile) });
    },
  };
}

export default defineConfig({
  plugins: [react(), shellAssets()],
  server: API_ORIGIN === undefined ? {} : { proxy: { "/api/chat/v1": { target: API_ORIGIN, ws: true } } },
  build: { outDir: "dist", emptyOutDir: true },
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
