// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/cloud-backup.mjs
// Responsibility:   Implements cloud-backup.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test wymagania PRD „Zapis pobrań do chmury, kopia zapasowa profilu” (ADR-0040): pobrany plik zapisany z panelu Nexus w chmurze (`Nexus/Pobrane`), kopia
// zapasowa profilu szyfrowana frazą synchronizacji i przywrócenie zakładek oraz ustawień z kopii.
//
// Użycie: node cloud-backup.mjs <chrome> <services/one-sync-server> <nexus-cloud/service>

import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {Harness, waitFor} from './harness.mjs';

const [chromeBinary, accountService, cloudService] = process.argv.slice(2);
if (!chromeBinary || !accountService || !cloudService) {
  console.error('Użycie: node cloud-backup.mjs <chrome> <services/one-sync-server> <nexus-cloud/service>');
  process.exit(2);
}

const REPORT = `Raport Nexus ${randomBytes(4).toString('hex')}\n`;
const site = createServer((request, response) => {
  if (request.url === '/raport.txt') {
    response.writeHead(200, {
      'content-type': 'text/plain; charset=utf-8',
      'content-disposition': 'attachment; filename="raport.txt"',
    });
    response.end(REPORT);
    return;
  }
  response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
  response.end('<!doctype html><title>Pobieranie</title><a id="pobierz" href="/raport.txt">Pobierz</a>');
});
await new Promise((resolve) => site.listen(0, '127.0.0.1', resolve));
const siteUrl = `http://127.0.0.1:${site.address().port}`;

await new Harness('backup').run(async (harness) => {
  try {
    await harness.startAccount(accountService);
    await harness.createAccount();
    const cloudUrl = await harness.startCloud(cloudService);
    const passphrase = `fraza-${randomBytes(8).toString('hex')}`;

    const browser = await harness.launch(chromeBinary, 'profile', [`--nexus-cloud-url=${cloudUrl}`]);
    await harness.signIn(browser, 'profil', passphrase);

    // Pobranie pliku w przeglądarce.
    const page = await browser.newPage();
    await page.goto(siteUrl);
    const download = await Promise.all([page.waitForEvent('download'), page.click('#pobierz')])
        .then(([item]) => item);
    await download.path();
    console.log(`[przeglądarka] pobrano ${download.suggestedFilename()}`);

    // Dane profilu objęte kopią: zakładka i ustawienie.
    const bookmarkTitle = `Kopia Nexus ${harness.suffix}`;
    const manager = await browser.newPage();
    await manager.goto('chrome://bookmarks');
    await manager.evaluate((title) => chrome.bookmarks.create({parentId: '1', title, url: 'https://nexus-one.test/kopia'}),
        bookmarkTitle);
    const settings = await browser.newPage();
    await settings.goto('chrome://settings/appearance');
    await settings.evaluate(() => chrome.settingsPrivate.setPref('browser.show_home_button', true));

    const panel = await browser.newPage();
    await panel.goto('chrome://nexus-sidebar.top-chrome/');
    const app = panel.locator('nexus-sidebar-app');
    await app.locator('nav button[data-section="cloud"]').click();

    // Zapis pobranego pliku w chmurze (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”).
    const downloadRow = app.locator('.downloads li', {hasText: 'raport.txt'});
    await downloadRow.waitFor({timeout: 30_000});
    await downloadRow.locator('button.save-download').click();
    const saved = await waitFor('plik w Nexus/Pobrane', async () => {
      const nexus = await harness.cloudChild(null, 'Nexus');
      const folder = nexus && await harness.cloudChild(nexus.id, 'Pobrane');
      return folder && await harness.cloudChild(folder.id, 'raport.txt');
    });
    const savedContent = await harness.cloudApi('GET', `/v1/nodes/${saved.id}/content`);
    if (savedContent !== REPORT) {
      throw new Error(`Treść pliku w chmurze: ${JSON.stringify(savedContent)}`);
    }
    console.log('[panel] pobrany plik zapisany w chmurze: Nexus/Pobrane/raport.txt');

    // Kopia profilu szyfrowana frazą synchronizacji (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”).
    await app.locator('input[name=backup-passphrase]').fill(passphrase);
    await app.locator('button.create-backup').click();
    await app.locator('.backups li').first().waitFor({timeout: 60_000});
    const backups = (await harness.cloudApi('GET', '/v1/backups')).items;
    if (backups.length !== 1) {
      throw new Error(`Kopie w chmurze: ${JSON.stringify(backups)}`);
    }
    const sealed = await harness.cloudApi('GET', `/v1/nodes/${backups[0].nodeId}/content`);
    if (!sealed.startsWith('NXBK1\n') || sealed.includes(bookmarkTitle)) {
      throw new Error('Kopia nie jest zaszyfrowana w formacie NXBK1');
    }
    console.log(`[panel] kopia profilu w chmurze (${backups[0].size} B, NXBK1, treść zaszyfrowana)`);

    // Utrata danych: zakładka usunięta, ustawienie przywrócone do domyślnego.
    await manager.evaluate(async (title) => {
      for (const node of await chrome.bookmarks.search(title)) {
        await chrome.bookmarks.remove(node.id);
      }
    }, bookmarkTitle);
    await settings.evaluate(() => chrome.settingsPrivate.setPref('browser.show_home_button', false));

    // Błędna fraza nie odszyfrowuje kopii.
    await app.locator('input[name=backup-passphrase]').fill('zla-fraza-synchronizacji');
    await app.locator('.backups li button.restore-backup').first().click();
    await app.locator('.error', {hasText: 'fraz'}).waitFor({timeout: 60_000});
    console.log('[panel] błędna fraza odrzucona');

    // Przywrócenie z poprawną frazą.
    await app.locator('input[name=backup-passphrase]').fill(passphrase);
    await app.locator('.backups li button.restore-backup').first().click();
    await app.locator('.restore-summary').waitFor({timeout: 60_000});
    await waitFor('zakładka przywrócona z kopii', async () =>
      (await manager.evaluate((title) => chrome.bookmarks.search(title), bookmarkTitle)).length > 0 || null);
    const homeButton = await settings.evaluate(() => chrome.settingsPrivate.getPref('browser.show_home_button'));
    if (homeButton.value !== true) {
      throw new Error('Ustawienie nie zostało przywrócone z kopii');
    }
    console.log('[panel] przywrócono zakładkę i ustawienie z kopii');
    console.log('WYNIK POZYTYWNY: zapis pobrań w chmurze i szyfrowana kopia profilu działają');
  } finally {
    site.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
