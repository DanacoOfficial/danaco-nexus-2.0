// Nexus One — test aliasu nexus:// (ADR-0029): adres `nexus://version` z wiersza poleceń przechodzi przez
// poprawiacz adresów i otwiera stronę `chrome://version` z nazwą Nexus One (ADR-0031). Przeglądarka jest uruchamiana
// bezpośrednio (Playwright nie pozwala podać adresu startowego), a test łączy się z nią przez CDP.
//
// Użycie: node nexus-scheme.mjs <binarka chrome>

import {spawn} from 'node:child_process';
import {join} from 'node:path';
import {chromium} from 'playwright-core';
import {Harness, waitFor} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node nexus-scheme.mjs <chrome>');
  process.exit(2);
}

await new Harness('scheme').run(async (harness) => {
  const port = 19000 + Math.floor(Math.random() * 1000);
  const chrome = spawn(
    chromeBinary,
    [
      '--headless',
      // Chromium otwiera strony chrome:// z wiersza poleceń tylko w trybie bez okna i za zgodą przełącznika;
      // ta sama reguła obowiązuje alias nexus://.
      '--allow-chrome-scheme-url',
      `--remote-debugging-port=${port}`,
      `--user-data-dir=${join(harness.workDir, 'profile')}`,
      '--no-first-run',
      '--password-store=basic',
      'nexus://version',
    ],
    {stdio: 'ignore'},
  );
  harness.processes.push(chrome);
  const browser = await waitFor('punkt CDP przeglądarki', () =>
    chromium.connectOverCDP(`http://127.0.0.1:${port}`).catch(() => null),
  );
  try {
    const pages = () => browser.contexts().flatMap((context) => context.pages());
    const page = await waitFor('karta nexus://version', () =>
      pages().find((candidate) => candidate.url().startsWith('chrome://version')),
    ).catch((error) => {
      throw new Error(`${error.message}; otwarte karty: ${pages().map((candidate) => candidate.url()).join(', ')}`);
    });
    await page.waitForLoadState('domcontentloaded');
    const text = await page.locator('body').innerText();
    // Nazwa produktu i autorzy z napisów GRIT po zmianie nazwy (ADR-0031), w języku interfejsu.
    if (!text.includes('Nexus One') || !text.includes('Danaco') || text.includes('Chromium')) {
      throw new Error(`Strona wersji bez nazwy Nexus One: ${text.slice(0, 200)}`);
    }
    console.log(`nexus://version → ${page.url()}`);
    console.log('WYNIK POZYTYWNY: alias nexus:// otwiera stronę wewnętrzną');
  } finally {
    await browser.close().catch(() => undefined);
  }
});
