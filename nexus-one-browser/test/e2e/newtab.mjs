// Nexus One — test strony nowej karty (ADR-0034): `chrome://newtab` otwiera stronę Nexus, pierwsze
// wyrenderowanie mieści się w budżecie NF-2 (300 ms od startu nawigacji), a zapytanie z pola wyszukiwania
// prowadzi do wyników domyślnej wyszukiwarki profilu.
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
  const input = page.locator('nexus-newtab-app input[name=q]');
  await input.waitFor({timeout: 30_000});
  await page.waitForFunction(
      () => !document.querySelector('nexus-newtab-app')?.shadowRoot?.querySelector('input[name=q]')?.disabled);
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
    throw new Error(`FCP nowej karty ${median} ms przekracza budżet NF-2 (${NF2_BUDGET_MS} ms)`);
  }
  console.log('WYNIK POZYTYWNY: strona nowej karty Nexus, FCP w budżecie NF-2, wyszukiwanie działa');
});
