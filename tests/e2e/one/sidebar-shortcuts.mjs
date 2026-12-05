// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/sidebar-shortcuts.mjs
// Responsibility:   Implements sidebar-shortcuts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test skrótów paneli bocznych (wymaganie PRD „Sidebar z modułami”, ADR-0038): Alt+Shift+S przełącza panel Nexus, Alt+Shift+K panel
// asystenta. Skróty przeglądarki reagują wyłącznie na zdarzenia systemowe (zdarzenia z DevTools ich nie wyzwalają),
// dlatego przeglądarka działa z oknem na serwerze Xvfb, a klawisze wysyła xdotool. Zrzuty ekranu po każdym kroku
// trafiają do katalogu diagnostycznego testu.
//
// Użycie: xvfb-run -a -s "-screen 0 1600x1000x24" node sidebar-shortcuts.mjs <chrome>

import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {join} from 'node:path';
import {Harness, sleep, waitFor} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary || !process.env.DISPLAY) {
  console.error('Użycie: xvfb-run -a node sidebar-shortcuts.mjs <chrome>');
  process.exit(2);
}

// Skrót wysłany do okna przeglądarki jako zdarzenie X (jak z klawiatury); Xvfb nie ma menedżera okien, więc okno
// dostaje fokus bezpośrednio (XSetInputFocus).
const pressKeys = (windowTitle, keys) =>
  execFileSync('xdotool', ['search', '--sync', '--name', windowTitle, 'windowfocus', '--sync', 'key', '--clearmodifiers', keys]);

const server = createServer((request, response) => {
  response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
  response.end('<!doctype html><title>Skróty Nexus</title><h1>ok</h1>');
});
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));

const SIDEBAR = 'chrome://nexus-sidebar.top-chrome/';
const ASSISTANT = 'chrome://nexus-assistant.top-chrome/';

await new Harness('shortcuts').run(async (harness) => {
  try {
    harness.accountUrl = 'http://127.0.0.1:9';
    const browser = await harness.launch(chromeBinary, 'profile', [], {headless: false});
    const page = await browser.newPage();
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.bringToFront();
    const cdp = await browser.newCDPSession(page);
    const open = async (url) =>
      (await cdp.send('Target.getTargets')).targetInfos.some((target) => target.url.startsWith(url));
    const expectPanel = async (url, shown, description) => {
      try {
        await waitFor(description, async () => ((await open(url)) === shown) || null, 30_000);
      } catch (error) {
        const targets = (await cdp.send('Target.getTargets')).targetInfos.map((target) => `${target.type} ${target.url}`);
        console.error(`[skróty] cele DevTools: ${targets.join(' | ')}`);
        throw error;
      }
      console.log(`[skróty] ${description}`);
    };

    // Otwarcie i zamknięcie panelu potwierdzają histogramy przeglądarki: SidePanel.OpenOrChangeEntryTrigger przy
    // każdym otwarciu i przełączeniu panelu (SidePanel.OpenTrigger liczy tylko otwarcia),
    // SidePanel.Assistant.ShownDuration przy ukryciu panelu asystenta. Cel DevTools panelu nie wystarcza, bo zawartość
    // WebUI górnego paska bywa wczytana z wyprzedzeniem i zostaje w pamięci po zamknięciu.
    const histogramCount = async (name) => {
      const {histograms} = await cdp.send('Browser.getHistograms', {query: name});
      return histograms.filter((histogram) => histogram.name === name).reduce((sum, histogram) => sum + histogram.count, 0);
    };
    const shows = () => histogramCount('SidePanel.OpenOrChangeEntryTrigger');
    const closes = () => histogramCount('SidePanel.Assistant.ShownDuration');
    // Zrzut całego ekranu Xvfb (z panelem bocznym) do katalogu diagnostycznego.
    const snapshot = (name) => execFileSync('import', ['-window', 'root', join(harness.workDir, `${name}.png`)]);
    const press = async (keys, description, counter) => {
      const before = await counter();
      pressKeys('Skróty Nexus', keys);
      try {
        await waitFor(description, async () => (await counter()) > before || null, 30_000);
      } finally {
        // Animacja otwierania i zamykania panelu trwa ułamek sekundy; zrzut i kolejny skrót — po jej zakończeniu.
        await sleep(1_500);
        snapshot(description.replaceAll(/[^a-z0-9]+/gi, '-'));
      }
      console.log(`[skróty] ${description}`);
    };
    console.log(`[skróty] histogramy przed testem: pokazania ${await shows()}, zamknięcia ${await closes()}`);
    await press('alt+shift+s', 'Alt+Shift+S otwiera panel Nexus', shows);
    await expectPanel(SIDEBAR, true, 'panel Nexus ma zawartość chrome://nexus-sidebar.top-chrome');
    await press('alt+shift+k', 'Alt+Shift+K otwiera panel asystenta', shows);
    await expectPanel(ASSISTANT, true, 'panel asystenta ma zawartość chrome://nexus-assistant.top-chrome');
    await press('alt+shift+k', 'ponowne Alt+Shift+K zamyka panel asystenta', closes);
    console.log('WYNIK POZYTYWNY: skróty paneli bocznych działają');
  } finally {
    server.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
