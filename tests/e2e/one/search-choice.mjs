// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/search-choice.mjs
// Responsibility:   Implements search-choice.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test ekranu wyboru wyszukiwarki (ADR-0010, ADR-0036): nowy profil jest kwalifikowany do ekranu
// wyboru niezależnie od regionu. Warunek kwalifikacji przeglądarka zapisuje przy ładowaniu profilu w histogramie
// Search.ChoiceScreenProfileInitConditions (kEligible = 6, kNotInRegionalScope = 2).
//
// Użycie: node search-choice.mjs <binarka chrome>

import {Harness} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node search-choice.mjs <chrome>');
  process.exit(2);
}
const HISTOGRAM = 'Search.ChoiceScreenProfileInitConditions';

await new Harness('search-choice').run(async (harness) => {
  harness.accountUrl = 'http://127.0.0.1:9';
  // Harness uruchamia z --no-first-run; ten przełącznik przywraca ekran wyboru w trybie automatyzacji.
  const browser = await harness.launch(chromeBinary, 'profile', ['--ignore-no-first-run-for-search-engine-choice-screen']);
  const page = await browser.newPage();
  await page.goto(`chrome://histograms/#${HISTOGRAM}`);
  const text = await page.locator('body').innerText();
  const section = text.slice(text.indexOf(HISTOGRAM), text.indexOf(HISTOGRAM) + 600);
  console.log(`[choice] ${section.replace(/\s+/g, ' ').slice(0, 300)}`);
  if (!text.includes(HISTOGRAM)) {
    throw new Error('Brak histogramu warunków ekranu wyboru');
  }
  if (/(^|\n)\s*2\s/.test(section) || !/(^|\n)\s*6\s/.test(section)) {
    throw new Error('Profil nie jest kwalifikowany do ekranu wyboru wyszukiwarki');
  }
  // Domyślne wartości preferencji prywatności nowego profilu (chrome://prefs-internals, JSON).
  await page.goto('chrome://prefs-internals/');
  const prefs = JSON.parse(await page.locator('body').innerText());
  const value = (entry) => (entry !== null && typeof entry === 'object' ? entry.value : entry);
  const suggest = value(prefs.search?.suggest_enabled);
  console.log(`[prefs] search.suggest_enabled: ${JSON.stringify(prefs.search?.suggest_enabled)}`);
  if (suggest !== false) {
    throw new Error(`Podpowiedzi omniboksu nie są wyłączone domyślnie: ${suggest}`);
  }
  if (value(prefs.spellcheck?.use_spelling_service) === true) {
    throw new Error('Sprawdzanie pisowni online jest włączone domyślnie');
  }
  console.log('WYNIK POZYTYWNY: nowy profil kwalifikowany do ekranu wyboru wyszukiwarki, podpowiedzi wyłączone');
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
