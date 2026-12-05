// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/newtab.mjs
// Responsibility:   Implements newtab.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test strony nowej karty (ADR-0034, projekt okna ADR-0047): `chrome://newtab` otwiera stronę Nexus,
// pierwsze wyrenderowanie mieści się w budżecie otwarcia nowej karty (poniżej 300 ms od startu nawigacji), strona pokazuje znak, godzinę
// i tryby pola; „Zapytaj Nexus” otwiera panel asystenta (wyzwalacz kNewTabPage), a „Szukaj w sieci” prowadzi
// do wyników domyślnej wyszukiwarki profilu.
//
// Użycie: node newtab.mjs <binarka chrome>

import {Harness} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node newtab.mjs <chrome>');
  process.exit(2);
}
const NF2_BUDGET_MS = 300;
const RUNS = 7;

await new Harness('newtab').run(async (harness) => {
  harness.accountUrl = 'http://127.0.0.1:9';
  const browser = await harness.launch(chromeBinary, 'profile');

  const paints = [];
  for (let run = 0; run < RUNS; run += 1) {
    const page = await browser.newPage();
    await page.goto('chrome://newtab/', {waitUntil: 'commit'});
    if (!page.url().startsWith('chrome://nexus-newtab')) {
      throw new Error(`chrome://newtab otworzył ${page.url()}`);
    }
    paints.push(await page.evaluate(() => new Promise((resolve) => {
      new PerformanceObserver((list) => {
        const paint = list.getEntriesByName('first-contentful-paint')[0];
        if (paint) {
          resolve(paint.startTime);
        }
      }).observe({type: 'paint', buffered: true});
    })));
    if (run < RUNS - 1) {
      await page.close();
    }
  }
  const sorted = [...paints].sort((a, b) => a - b);
  const median = Math.round(sorted[Math.floor(sorted.length / 2)]);
  console.log(`[newtab] FCP: mediana ${median} ms (próbki: ${paints.map(Math.round).join(', ')})`);

  const page = browser.pages().at(-1);
  const app = page.locator('nexus-newtab-app');
  const input = app.locator('input[name=q]');
  await input.waitFor({timeout: 30_000});

  // Znak i godzina: sygnet wczytany z zasobów strony, godzina w formacie hh:mm.
  await page.waitForFunction(() => {
    const img = document.querySelector('.brand img');
    return img instanceof HTMLImageElement && img.complete && img.naturalWidth > 0;
  }, null, {timeout: 30_000});
  const time = (await app.locator('.when time').textContent()).trim();
  if (!/^\d{1,2}:\d{2}/.test(time)) {
    throw new Error(`godzina na stronie: „${time}”`);
  }
  console.log(`[newtab] znak wczytany, godzina ${time}`);

  // „Zapytaj Nexus” (tryb domyślny) otwiera panel asystenta z wyzwalaczem strony nowej karty (kNewTabPage = 19).
  const cdp = await browser.newCDPSession(page);
  const newTabPageOpens = async () => {
    const {histogram} = await cdp.send('Browser.getHistogram', {name: 'SidePanel.OpenTrigger'}).catch(() => ({}));
    return histogram?.buckets.filter((bucket) => bucket.low === 19).reduce((sum, bucket) => sum + bucket.count, 0) ?? 0;
  };
  if ((await app.locator('.mode-ask').getAttribute('aria-pressed')) !== 'true') {
    throw new Error('tryb „Zapytaj Nexus” nie jest domyślny');
  }
  const opensBefore = await newTabPageOpens();
  await input.fill('Przywitaj się.');
  await input.press('Enter');
  await page.waitForFunction(() => document.querySelector('nexus-newtab-app')?.shadowRoot
      ?.querySelector('input[name=q]')?.value === '', null, {timeout: 30_000});
  const deadline = Date.now() + 30_000;
  while ((await newTabPageOpens()) <= opensBefore) {
    if (Date.now() > deadline) {
      throw new Error('„Zapytaj Nexus” nie otworzył panelu asystenta');
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  console.log('[newtab] „Zapytaj Nexus” otworzył panel asystenta');

  await app.locator('.mode-web').click();
  await page.waitForFunction(
      () => !document.querySelector('nexus-newtab-app')?.shadowRoot?.querySelector('.mode-web')?.disabled);
  // Żądanie do wyszukiwarki obsługuje test (bez ruchu do sieci): liczy się adres zbudowany z szablonu.
  const query = 'nexus one przeglądarka';
  await page.route((url) => url.protocol === 'https:', (route) =>
    route.fulfill({status: 200, contentType: 'text/html', body: '<title>wyniki</title>'}));
  const searched = page.waitForRequest((request) => {
    const url = new URL(request.url());
    return url.protocol === 'https:' && [...url.searchParams.values()].includes(query);
  }, {timeout: 30_000});
  await input.fill(query);
  await input.press('Enter');
  console.log(`[newtab] wyszukiwanie → ${new URL((await searched).url()).origin}`);

  if (median > NF2_BUDGET_MS) {
    throw new Error(`FCP nowej karty ${median} ms przekracza budżet otwarcia nowej karty (${NF2_BUDGET_MS} ms)`);
  }
  console.log('WYNIK POZYTYWNY: strona nowej karty Nexus, FCP w budżecie otwarcia nowej karty, znak i godzina, „Zapytaj Nexus” otwiera panel, wyszukiwanie działa');
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
