// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/perf-metrics.mjs
// Responsibility:   Implements perf-metrics.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — pomiary wydajności przeglądarki (F11, wymagania PRD „Zimny start przeglądarki”, „Otwarcie nowej karty” i „Pamięć”) na zbudowanej binarce.
//
//   zimny start (poniżej 2 s): od uruchomienia procesu do gotowości punktu CDP i załadowania pierwszej karty
//         (mediana z N prób, każdy start na nowym profilu);
//   nowa karta (poniżej 300 ms): First Contentful Paint strony chrome://newtab liczony od startu nawigacji;
//   pamięć (mniej niż Microsoft Edge w tym samym scenariuszu): suma PSS wszystkich procesów przeglądarki po otwarciu 10 kart z lokalnego serwera stron.
//
// Wynik: JSON na stdout. Kod wyjścia 1, gdy mediana przekracza budżet zimnego startu lub nowej karty.
// Użycie: node browser-metrics.mjs <binarka chrome> [liczba prób, domyślnie 7]

import {spawn} from 'node:child_process';
import {createServer} from 'node:http';
import {mkdtempSync, readFileSync, readdirSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {chromium} from 'playwright-core';

const [chromeBinary, runsArg] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node browser-metrics.mjs <chrome> [próby]');
  process.exit(2);
}
const RUNS = Number(runsArg ?? 7);
const BUDGET = {coldStartMs: 2000, newTabMs: 300};
const TABS = 10;

const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};

// Strony testowe pomiaru pamięci: typowa treść (tekst, obrazy SVG, skrypt) serwowana lokalnie — pomiar bez sieci.
function startPages() {
  const server = createServer((request, response) => {
    const id = Number(new URL(request.url, 'http://x').searchParams.get('id') ?? 0);
    const paragraphs = Array.from({length: 200}, (_, index) =>
      `<p>Akapit ${index} strony ${id}: ${'treść '.repeat(40)}</p>`).join('');
    const images = Array.from({length: 20}, (_, index) =>
      `<svg width="120" height="80"><rect width="120" height="80" fill="hsl(${(id * 37 + index * 11) % 360},60%,50%)"/></svg>`).join('');
    response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
    response.end(`<!doctype html><title>Strona ${id}</title>${images}${paragraphs}
      <script>const data = Array.from({length: 20000}, (_, i) => ({i, s: String(i)})); document.title += data.length;</script>`);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve({server, url: `http://127.0.0.1:${server.address().port}`})));
}

function launch(profile, port) {
  return spawn(chromeBinary, [
    '--headless',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profile}`,
    '--no-first-run',
    '--password-store=basic',
    '--disable-background-networking',
    'about:blank',
  ], {stdio: 'ignore'});
}

async function connect(port, deadline) {
  for (;;) {
    try {
      return await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
    } catch (error) {
      if (Date.now() > deadline) {
        throw error;
      }
      await new Promise((resolve) => setTimeout(resolve, 20));
    }
  }
}

// PSS (proporcjonalny udział pamięci, bez podwójnego liczenia współdzielonych stron) drzewa procesów.
function treePssKb(rootPid) {
  const children = new Map();
  for (const entry of readdirSync('/proc')) {
    if (!/^\d+$/.test(entry)) {
      continue;
    }
    try {
      const ppid = Number(/^PPid:\s+(\d+)/m.exec(readFileSync(`/proc/${entry}/status`, 'utf8'))[1]);
      children.set(ppid, [...(children.get(ppid) ?? []), Number(entry)]);
    } catch {
      // Proces zakończył się w trakcie odczytu.
    }
  }
  let total = 0;
  const stack = [rootPid];
  while (stack.length) {
    const pid = stack.pop();
    try {
      total += Number(/^Pss:\s+(\d+)/m.exec(readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8'))[1]);
    } catch {
      // Proces zakończył się w trakcie odczytu.
    }
    stack.push(...(children.get(pid) ?? []));
  }
  return total;
}

const pages = await startPages();
const coldStarts = [];
const newTabs = [];
let memory = null;
try {
  for (let run = 0; run < RUNS; run += 1) {
    const profile = mkdtempSync(join(tmpdir(), 'nexus-perf-'));
    const port = 19500 + run;
    const started = performance.now();
    const chrome = launch(profile, port);
    try {
      const browser = await connect(port, Date.now() + 30_000);
      const context = browser.contexts()[0];
      const first = context.pages()[0] ?? await context.waitForEvent('page');
      await first.waitForLoadState('load');
      coldStarts.push(performance.now() - started);

      // First Contentful Paint liczony od startu nawigacji (Paint Timing) — bez narzutu sterowania przez CDP.
      const tab = await context.newPage();
      await tab.goto('chrome://newtab/', {waitUntil: 'commit'});
      newTabs.push(await tab.evaluate(() => new Promise((resolve) => {
        new PerformanceObserver((list) => {
          const paint = list.getEntriesByName('first-contentful-paint')[0];
          if (paint) {
            resolve(paint.startTime);
          }
        }).observe({type: 'paint', buffered: true});
      })));

      if (run === RUNS - 1) {
        for (let index = 0; index < TABS; index += 1) {
          const page = await context.newPage();
          await page.goto(`${pages.url}/?id=${index}`, {waitUntil: 'load'});
        }
        await new Promise((resolve) => setTimeout(resolve, 3000));
        memory = {tabs: TABS, pssMb: Math.round(treePssKb(chrome.pid) / 1024)};
      }
      await browser.close();
    } finally {
      chrome.kill('SIGTERM');
      await new Promise((resolve) => chrome.once('exit', resolve));
      rmSync(profile, {recursive: true, force: true});
    }
  }
} finally {
  pages.server.close();
}

const result = {
  binary: chromeBinary,
  runs: RUNS,
  coldStartMs: {median: Math.round(median(coldStarts)), samples: coldStarts.map(Math.round)},
  newTabMs: {median: Math.round(median(newTabs)), samples: newTabs.map(Math.round)},
  memory,
  budget: BUDGET,
};
console.log(JSON.stringify(result, null, 2));
const failed = result.coldStartMs.median > BUDGET.coldStartMs || result.newTabMs.median > BUDGET.newTabMs;
console.log(failed ? 'WYNIK NEGATYWNY: przekroczony budżet zimnego startu lub nowej karty' : 'WYNIK POZYTYWNY: budżety zimnego startu i nowej karty spełnione');
process.exit(failed ? 1 : 0);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
