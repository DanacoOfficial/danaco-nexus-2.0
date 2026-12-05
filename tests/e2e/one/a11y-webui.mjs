// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/a11y-webui.mjs
// Responsibility:   Implements a11y-webui.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — audyt dostępności stron Nexus (PRD „Dostępność”: WCAG 2.2 AA, brak naruszeń axe o wadze serious/critical).
// Strony: nowa karta, Workspaces, logowanie, panel asystenta, panel Nexus oraz jego pełne strony nexus://cloud
// i nexus://collections — w motywie jasnym i ciemnym.
//
// Użycie: node a11y-webui.mjs <binarka chrome>

import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {Harness} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node a11y-webui.mjs <chrome>');
  process.exit(2);
}
const axeSource = readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8');
const PAGES = [
  'chrome://nexus-newtab/',
  'chrome://nexus-workspaces/',
  'chrome://nexus-signin/',
  'chrome://nexus-assistant.top-chrome/',
  'chrome://nexus-sidebar.top-chrome/',
  'chrome://cloud/',
  'chrome://collections/',
];

// Audyt w cieniu komponentów Lit: axe obsługuje shadow DOM, reguły WCAG 2.x A/AA oraz 2.2 AA.
async function audit(page) {
  await page.evaluate(axeSource);
  return page.evaluate(async () => {
    const result = await globalThis.axe.run(document, {
      runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']},
    });
    return result.violations
        .filter((violation) => ['serious', 'critical'].includes(violation.impact))
        .map((violation) => `${violation.id} (${violation.nodes.length})`);
  });
}

await new Harness('a11y').run(async (harness) => {
  harness.accountUrl = 'http://127.0.0.1:9';
  const browser = await harness.launch(chromeBinary, 'profile');
  const failures = [];
  for (const scheme of ['light', 'dark']) {
    const page = await browser.newPage();
    await page.emulateMedia({colorScheme: scheme});
    for (const url of PAGES) {
      await page.goto(url);
      await page.waitForLoadState('load');
      // Komponenty renderują się asynchronicznie (Mojo) — chwila na pierwsze dane.
      await page.waitForTimeout(500);
      const violations = await audit(page);
      console.log(`[${scheme}] ${url}: ${violations.length === 0 ? 'bez naruszeń' : violations.join(', ')}`);
      if (violations.length > 0) {
        failures.push(`${scheme} ${url}: ${violations.join(', ')}`);
      }
    }
    await page.close();
  }
  if (failures.length > 0) {
    throw new Error(`Naruszenia WCAG (serious/critical):\n${failures.join('\n')}`);
  }
  console.log('WYNIK POZYTYWNY: strony Nexus bez naruszeń axe serious/critical w obu motywach');
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
