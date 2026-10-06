import { spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const webDirectory = join(dirname(fileURLToPath(import.meta.url)), "..", "apps", "web");
const STAGES = ["production", "staging"];

function buildStage(stage) {
  const result = spawnSync("pnpm", ["exec", "astro", "build"], { cwd: webDirectory, stdio: "inherit", env: { ...process.env, SITE_STAGE: stage, ASTRO_TELEMETRY_DISABLED: "1" } });
  if (result.status !== 0) throw new Error(`Budowa wariantu ${stage} zakończona kodem ${result.status}`);
}

/** Adresy witryny i ich dawne odpowiedniki: wejście generatora przekierowań 301 (jedna mapa 301 w migracji). */
async function writeSiteUrls() {
  process.env.SITE_STAGE = "production";
  const { sitemapEntries } = await import("../apps/web/src/lib/channels.js");
  const { default: sitemap } = await import("../apps/web/src/data/sitemap.json", { with: { type: "json" } });
  const addresses = sitemapEntries().map((page) => ({ address: page.path, previous: sitemap.previousPaths[page.path] ?? [] }));
  mkdirSync(join(webDirectory, "dist"), { recursive: true });
  writeFileSync(join(webDirectory, "dist", "site-urls.json"), `${JSON.stringify({ addresses }, null, 2)}\n`);
}

for (const stage of STAGES) buildStage(stage);
await writeSiteUrls();
console.log(`build-both: zbudowano ${STAGES.join(" i ")}`);
