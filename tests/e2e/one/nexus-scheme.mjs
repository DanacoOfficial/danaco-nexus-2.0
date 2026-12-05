// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/nexus-scheme.mjs
// Responsibility:   Implements nexus-scheme.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test aliasu nexus:// (ADR-0029): adres `nexus://version` z wiersza poleceń przechodzi przez
// poprawiacz adresów i otwiera stronę `chrome://version` z nazwą Nexus One (ADR-0031), a `nexus://collections`
// pełną stronę kolekcji panelu Nexus (ADR-0038). Przeglądarka jest uruchamiana bezpośrednio (Playwright nie pozwala
// podać adresu startowego), a test łączy się z nią przez CDP. Tryb bez okna przyjmuje jeden adres startowy, więc
// każdy adres ma osobną instancję.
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
  // Uruchamia przeglądarkę z adresem startowym `alias`, czeka na kartę o adresie `expected` i sprawdza ją.
  const openAlias = async (alias, expected, check) => {
    const port = 19000 + Math.floor(Math.random() * 1000);
    const chrome = spawn(
      chromeBinary,
      [
        '--headless',
        // Chromium otwiera strony chrome:// z wiersza poleceń tylko w trybie bez okna i za zgodą przełącznika;
        // ta sama reguła obowiązuje alias nexus://.
        '--allow-chrome-scheme-url',
        `--remote-debugging-port=${port}`,
        `--user-data-dir=${join(harness.workDir, alias.replaceAll(/[^a-z]+/g, '-'))}`,
        '--no-first-run',
        '--password-store=basic',
        alias,
      ],
      {stdio: 'ignore'},
    );
    harness.processes.push(chrome);
    const browser = await waitFor('punkt CDP przeglądarki', () =>
      chromium.connectOverCDP(`http://127.0.0.1:${port}`).catch(() => null),
    );
    try {
      const pages = () => browser.contexts().flatMap((context) => context.pages());
      const page = await waitFor(`karta ${alias}`, () =>
        pages().find((candidate) => candidate.url().startsWith(expected)),
      ).catch((error) => {
        throw new Error(`${error.message}; otwarte karty: ${pages().map((candidate) => candidate.url()).join(', ')}`);
      });
      await check(page);
      console.log(`${alias} → ${page.url()}`);
    } finally {
      await browser.close().catch(() => undefined);
    }
  };

  // Uruchamia przeglądarkę z adresem startowym `alias` i czeka na cel DevTools o adresie `expected` i tytule `title`.
  const openAliasTarget = async (alias, expected, title) => {
    const port = 19000 + Math.floor(Math.random() * 1000);
    harness.processes.push(spawn(
      chromeBinary,
      ['--headless', '--allow-chrome-scheme-url', `--remote-debugging-port=${port}`,
        `--user-data-dir=${join(harness.workDir, alias.replaceAll(/[^a-z]+/g, '-'))}`, '--no-first-run',
        '--password-store=basic', alias],
      {stdio: 'ignore'},
    ));
    const target = await waitFor(`cel ${expected}`, async () => {
      const targets = await fetch(`http://127.0.0.1:${port}/json/list`).then((response) => response.json()).catch(() => []);
      return targets.find((candidate) => candidate.url === expected && candidate.title === title);
    });
    console.log(`${alias} → ${target.url} (${target.title})`);
  };

  await openAlias('nexus://version', 'chrome://version', async (page) => {
    await page.waitForLoadState('domcontentloaded');
    const text = await page.locator('body').innerText();
    // Nazwa produktu i autorzy z napisów GRIT po zmianie nazwy (ADR-0031), w języku interfejsu.
    if (!text.includes('Nexus One') || !text.includes('Danaco') || text.includes('Chromium')) {
      throw new Error(`Strona wersji bez nazwy Nexus One: ${text.slice(0, 200)}`);
    }
  });
  // Pełna strona panelu Nexus pod aliasem (wymaganie PRD „Strony wewnętrzne pod `nexus://`”, ADR-0038). Kontroler panelu jest WebUI górnego paska, więc karta
  // ma w DevTools typ `browser_ui` i Playwright nie zwraca jej jako strony — test sprawdza listę celów przeglądarki.
  await openAliasTarget('nexus://collections', 'chrome://collections/', 'Panel Nexus');
  console.log('WYNIK POZYTYWNY: alias nexus:// otwiera strony wewnętrzne');
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
