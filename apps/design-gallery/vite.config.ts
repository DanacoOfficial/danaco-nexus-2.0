// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/vite.config.ts
// Responsibility:   Implements vite.config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, type Plugin } from "vite";

const galleryDir = dirname(fileURLToPath(import.meta.url));
const iconsDir = resolve(galleryDir, "../../packages/design-brand/dist/icons/app");
const themeBootFile = resolve(galleryDir, "../../packages/design-shell/dist/theme-boot.js");

/** Polityka aplikacji z powłoką (architektura design, rozdział „Bezpieczeństwo i limity”): bez `unsafe-inline`; wariant „pochodzenie na aplikację” dopisuje pochodzenie usługi Premium. */
const SHELL_CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self'",
  "connect-src 'self' https://agent.danaco-nexus.pl",
  "img-src 'self' data:",
  "font-src 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

/** Wtyczka serwuje ikony aplikacji i skrypt motywu z pakietów z pochodzenia strony jak w aplikacji. */
function shellAssets(): Plugin {
  return {
    name: "shell-assets",
    generateBundle() {
      for (const name of readdirSync(iconsDir)) {
        this.emitFile({
          type: "asset",
          fileName: `brand/icons/app/${name}`,
          source: readFileSync(join(iconsDir, name)),
        });
      }
      this.emitFile({
        type: "asset",
        fileName: "theme-boot.js",
        source: readFileSync(themeBootFile),
      });
    },
    configurePreviewServer(server) {
      server.middlewares.use((request, response, next) => {
        if (request.url?.startsWith("/shell-")) {
          response.setHeader("Content-Security-Policy", SHELL_CSP);
        }
        next();
      });
    },
  };
}

export default defineConfig({
  plugins: [tailwindcss(), shellAssets()],
  build: {
    outDir: "dist",
    emptyOutDir: true,
    rollupOptions: {
      input: {
        main: "index.html",
        react: "react.html",
        lit: "lit.html",
        auth: "auth.html",
        "shell-react": "shell-react.html",
        "shell-lit": "shell-lit.html",
      },
    },
  },
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
