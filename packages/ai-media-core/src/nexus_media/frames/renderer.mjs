// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-core/src/nexus_media/frames/renderer.mjs
// Responsibility:   Implements renderer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nagrywarka klatek strony HTML. Czas ustawia window.__seek, więc wynik nie zależy od szybkości
// maszyny. Wywołanie: node renderer.mjs, konfiguracja JSON na stdin (adres strony nie trafia do
// listy procesów). Ostatnia linia stdout to wynik JSON. Pakiet playwright musi być dostępny przez
// NODE_PATH.
import { createRequire } from "node:module";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const { chromium } = createRequire(import.meta.url)("playwright");
const config = JSON.parse(readFileSync(0, "utf8"));
const pageErrors = [];

const browser = await chromium.launch({
  executablePath: config.chrome,
  args: ["--force-color-profile=srgb", "--disable-lcd-text", "--font-render-hinting=none"],
});

async function openPage() {
  const page = await browser.newPage({
    viewport: { width: config.width, height: config.height },
    deviceScaleFactor: config.scale,
  });
  page.on("pageerror", (error) => pageErrors.push(error.message));
  await page.goto(config.url);
  await page.waitForFunction(() => window.__gotowe === true, null, {
    timeout: config.readyTimeoutMs,
  });
  return page;
}

async function sceneDuration(page) {
  const duration = await page.evaluate(() => window.__scena && window.__scena.czas);
  if (!Number.isFinite(duration) || duration <= 0) {
    throw new Error("Strona nie podaje dodatniego czasu window.__scena.czas.");
  }
  return duration;
}

async function readPlan() {
  const page = await openPage();
  return { plan: await page.evaluate(() => window.__plan ?? null) };
}

async function renderFrames() {
  mkdirSync(config.outputDir, { recursive: true });
  const probe = await openPage();
  const durationMs = await sceneDuration(probe);
  await probe.close();
  const total = Math.round((durationMs / 1000) * config.fps);
  const first = Math.round(config.startSeconds * config.fps);
  const last =
    config.endSeconds === null ? total : Math.min(total, Math.round(config.endSeconds * config.fps));
  const pages = await Promise.all(Array.from({ length: config.workers }, openPage));
  await Promise.all(
    pages.map(async (page, worker) => {
      const session = await page.context().newCDPSession(page);
      for (let index = first + worker; index < last; index += config.workers) {
        await page.evaluate((ms) => window.__seek(ms), (index * 1000) / config.fps);
        const name = String(index).padStart(config.digits, "0");
        const shot = await session.send("Page.captureScreenshot", {
          format: "png",
          optimizeForSpeed: true,
          captureBeyondViewport: false,
          clip: { x: 0, y: 0, width: config.width, height: config.height, scale: config.scale },
        });
        writeFileSync(`${config.outputDir}/${name}.png`, Buffer.from(shot.data, "base64"));
      }
    }),
  );
  return { frames: Math.max(0, last - first), first, durationMs };
}

let outcome;
try {
  outcome = config.mode === "plan" ? await readPlan() : await renderFrames();
  outcome.browserVersion = browser.version();
} catch (error) {
  pageErrors.push(String(error && error.message ? error.message : error));
}
await browser.close();
if (pageErrors.length > 0) {
  console.error(JSON.stringify({ errors: pageErrors }));
  process.exit(1);
}
console.log(JSON.stringify(outcome));

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
