import { spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const webDirectory = join(dirname(fileURLToPath(import.meta.url)), "..", "apps", "home-site");
const STAGES = ["production", "staging"];

function buildStage(stage) {
  const result = spawnSync("pnpm", ["exec", "astro", "build"], { cwd: webDirectory, stdio: "inherit", env: { ...process.env, SITE_STAGE: stage, ASTRO_TELEMETRY_DISABLED: "1" } });
  if (result.status !== 0) throw new Error(`Budowa wariantu ${stage} zakończona kodem ${result.status}`);
}

/** Adresy witryny i ich dawne odpowiedniki: wejście generatora przekierowań 301 (jedna mapa 301 w migracji). */
async function writeSiteUrls() {
  process.env.SITE_STAGE = "production";
  process.chdir(webDirectory);
  const { addressEntries } = await import("../../apps/home-site/src/lib/channels.js");
  mkdirSync(join(webDirectory, "dist"), { recursive: true });
  writeFileSync(join(webDirectory, "dist", "site-urls.json"), `${JSON.stringify({ addresses: addressEntries() }, null, 2)}\n`);
}

function publishMedia() {
  const result = spawnSync("node", [join(webDirectory, "..", "..", "tools", "home-site-media", "publish.mjs")], { stdio: "inherit" });
  if (result.status !== 0) throw new Error(`Publikacja mediów zakończona kodem ${result.status}`);
}

publishMedia();
for (const stage of STAGES) buildStage(stage);
await writeSiteUrls();
console.log(`build-both: zbudowano ${STAGES.join(" i ")}`);
