// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/native-side-panels.mjs
// Responsibility:   Implements native-side-panels.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test wymagania PRD „Sidebar z modułami” (moduły z Chromium): panele boczne zakładek i listy czytelniczej działają
// w budowie Nexus One i pokazują dane profilu (ADR-0038).
//
// Użycie: node native-side-panels.mjs <chrome>

import {readFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {join} from 'node:path';
import {Harness, waitFor} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node native-side-panels.mjs <chrome>');
  process.exit(2);
}

// Strona odwiedzona przed testem — historia profilu nie jest pusta.
const server = createServer((request, response) => {
  response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
  response.end('<!doctype html><title>Strona historii Nexus</title><h1>ok</h1>');
});
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const visited = `http://127.0.0.1:${server.address().port}/`;

await new Harness('panels').run(async (harness) => {
  try {
    const browser = await harness.launch(chromeBinary, 'profile');
    const title = `Zakładka Nexus ${harness.suffix}`;
    const setup = await browser.newPage();
    await setup.goto(visited);
    await setup.goto('chrome://bookmarks');
    await setup.evaluate((title) => chrome.bookmarks.create({parentId: '1', title, url: 'https://nexus-one.test/'}), title);

    const panels = [
      // Widok główny panelu pokazuje foldery z liczbą zakładek — nowa zakładka jest w pasku zakładek.
      ['zakładki', 'chrome://bookmarks-side-panel.top-chrome/', 'Pasek zakładek | (1)'],
      ['lista czytelnicza', 'chrome://read-later.top-chrome/', null],
    ];
    for (const [name, url, expected] of panels) {
      const page = await browser.newPage();
      const response = await page.goto(url);
      if (!response?.ok()) {
        throw new Error(`Panel „${name}” (${url}): odpowiedź ${response?.status()}`);
      }
      // Tekst wszystkich węzłów razem z shadow DOM komponentów Polymer/Lit paneli.
      const deepText = () => page.evaluate(() => {
        const parts = [];
        const walk = (root) => {
          for (const node of root.childNodes) {
            if (node.nodeType === Node.TEXT_NODE) {
              parts.push(node.textContent.trim());
            }
            if (node.shadowRoot) {
              walk(node.shadowRoot);
            }
            walk(node);
          }
        };
        walk(document.body);
        return parts.filter(Boolean).join(' | ');
      });
      let text = '';
      try {
        await waitFor(`panel „${name}”`, async () => {
          text = await deepText();
          return (expected ? text.includes(expected) : text.length > 0) || null;
        }, 30_000);
      } catch (error) {
        console.error(`[panel] ${name}: ${text.slice(0, 1500)}`);
        throw error;
      }
      console.log(`[panel] ${name}: działa${expected ? `, widoczne „${expected}”` : ''}`);
    }
    // Ustalenie przeglądu bezpieczeństwa o kliencie GCM (ADR-0041): klient GCM nie łączy się z serwerami Google — w logu przeglądarki brak wpisów silnika GCM.
    const chromeLog = readFileSync(join(harness.workDir, 'profile.chrome.log'), 'utf8');
    const gcmLines = chromeLog.split('\n').filter((line) => line.includes('google_apis/gcm/engine'));
    if (gcmLines.length > 0) {
      throw new Error(`Klient GCM aktywny: ${gcmLines.slice(0, 3).join(' | ')}`);
    }
    console.log('[przeglądarka] brak ruchu klienta GCM');
    console.log('WYNIK POZYTYWNY: panele boczne zakładek i listy czytelniczej działają, bez GCM');
  } finally {
    server.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
