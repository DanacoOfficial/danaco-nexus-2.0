// Nexus One — test strony Workspaces (wymaganie PRD „Workspaces”, ADR-0033): karty bieżącego okna zapisane jako workspace pojawiają
// się na liście z liczbą kart i stanem „otwarty”, a usunięcie zdejmuje workspace z listy.
//
// Użycie: node workspaces.mjs <binarka chrome>

import {createServer} from 'node:http';
import {Harness} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node workspaces.mjs <chrome>');
  process.exit(2);
}

function startPages() {
  const server = createServer((request, response) => {
    const name = new URL(request.url, 'http://x').pathname.slice(1) || 'start';
    response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
    response.end(`<!doctype html><title>Strona ${name}</title><h1>${name}</h1>`);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve({server, url: `http://127.0.0.1:${server.address().port}`})));
}

await new Harness('workspaces').run(async (harness) => {
  const pages = await startPages();
  try {
    harness.accountUrl = 'http://127.0.0.1:9';
    const browser = await harness.launch(chromeBinary, 'profile');
    for (const name of ['projekt', 'notatki']) {
      const page = await browser.newPage();
      await page.goto(`${pages.url}/${name}`);
    }
    const workspaces = await browser.newPage();
    await workspaces.goto('chrome://nexus-workspaces/');
    const app = workspaces.locator('nexus-workspaces-app');
    await app.locator('input[name=title]').fill('Projekt Nexus');
    await app.locator('button[type=submit]').click();

    const item = app.locator('li.workspace', {hasText: 'Projekt Nexus'});
    await item.waitFor({timeout: 30_000});
    const meta = await item.locator('.meta').innerText();
    const tabs = await item.locator('.tabs li').allInnerTexts();
    console.log(`[workspaces] zapisano: ${meta} — ${tabs.join(', ')}`);
    if (!meta.includes('otwarty') || !tabs.includes('Strona projekt') || !tabs.includes('Strona notatki')) {
      throw new Error(`Nieoczekiwany workspace: ${meta} / ${tabs.join(', ')}`);
    }

    await item.locator('button.secondary').click();
    await item.waitFor({state: 'detached', timeout: 30_000});
    console.log('WYNIK POZYTYWNY: workspace zapisany z kart okna i usunięty');
  } finally {
    pages.server.close();
  }
});
