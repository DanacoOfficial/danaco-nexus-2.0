// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/sidebar-panel.mjs
// Responsibility:   Implements sidebar-panel.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test panelu Nexus (wymaganie PRD „Sidebar z modułami”, ADR-0038): historia z lokalnej usługi historii, pliki Nexus Cloud, notatka
// zapisana jako plik Markdown i kolekcja z bieżącą kartą zapisana jako dokument JSON w chmurze konta. Usługa Cloud
// działa jak w produkcji: PostgreSQL, MinIO z kluczem KMS i ClamAV.
//
// Użycie: node sidebar-panel.mjs <chrome> <services/one-sync-server> <nexus-cloud/service>

import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {Harness} from './harness.mjs';

const [chromeBinary, accountService, cloudService] = process.argv.slice(2);
if (!chromeBinary || !accountService || !cloudService) {
  console.error('Użycie: node sidebar-panel.mjs <chrome> <services/one-sync-server> <nexus-cloud/service>');
  process.exit(2);
}

const PAGE_TITLE = 'Artykuł do kolekcji Nexus';

const site = createServer((request, response) => {
  response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
  response.end(`<!doctype html><title>${PAGE_TITLE}</title><h1>ok</h1>`);
});
await new Promise((resolve) => site.listen(0, '127.0.0.1', resolve));
const siteUrl = `http://127.0.0.1:${site.address().port}/artykul`;

await new Harness('sidebar').run(async (harness) => {
  try {
    await harness.startAccount(accountService);
    await harness.createAccount();

    const cloudUrl = await harness.startCloud(cloudService);

    // Plik w chmurze konta przygotowany przez API (sekcja „Chmura” panelu).
    const cloud = (...args) => harness.cloudApi(...args);
    const report = 'Raport kwartalny Nexus';
    const upload = await cloud('POST', '/v1/uploads', {name: 'raport.txt', size: Buffer.byteLength(report), contentType: 'text/plain'});
    await cloud('PUT', `/v1/uploads/${upload.id}/parts/1`, report, 'application/octet-stream');
    await cloud('POST', `/v1/uploads/${upload.id}/complete`);
    const child = (parentId, name) => harness.cloudChild(parentId, name);

    const browser = await harness.launch(chromeBinary, 'profile', [`--nexus-cloud-url=${cloudUrl}`]);
    const sitePage = await browser.newPage();
    await sitePage.goto(siteUrl);
    await harness.signIn(browser, 'profil', `fraza-${randomBytes(8).toString('hex')}`);

    const panel = await browser.newPage();
    await panel.goto('chrome://nexus-sidebar.top-chrome/');
    const app = panel.locator('nexus-sidebar-app');
    const tab = (name) => app.locator(`nav button[data-section="${name}"]`);
    // Czeka na element panelu; komunikat błędu panelu przerywa oczekiwanie z jego treścią.
    const expectInPanel = async (locator, state = 'visible') => {
      const error = app.locator('.error');
      const winner = await Promise.race([
        locator.first().waitFor({state, timeout: 30_000}).then(() => 'ok'),
        error.first().waitFor({timeout: 30_000}).then(() => 'error'),
      ]);
      if (winner === 'error') {
        throw new Error(`Panel zgłosił błąd: ${await error.first().textContent()}`);
      }
    };

    // Historia: strona odwiedzona przed otwarciem panelu.
    await tab('history').click();
    await app.locator('.history .title', {hasText: PAGE_TITLE}).first().waitFor({timeout: 30_000});
    console.log('[panel] historia: widoczna odwiedzona strona');

    // Chmura: plik wgrany przez API.
    await tab('cloud').click();
    await app.locator('.cloud .title', {hasText: 'raport.txt'}).waitFor({timeout: 30_000});
    console.log('[panel] chmura: widoczny plik raport.txt');

    // Notatka: zapis w chmurze jako Nexus/Notatki/Plan.md.
    await tab('notes').click();
    await app.locator('input[name=note-title]').fill('Plan');
    await app.locator('textarea[name=note-text]').fill('# Plan\n\n- przegląd panelu Nexus');
    await app.locator('form.note button[type=submit]').click();
    await expectInPanel(app.locator('.notes .title', {hasText: 'Plan'}));
    const nexusFolder = await child(null, 'Nexus');
    const note = await child((await child(nexusFolder.id, 'Notatki')).id, 'Plan.md');
    const noteText = await cloud('GET', `/v1/nodes/${note.id}/content`);
    if (!noteText.includes('przegląd panelu Nexus')) {
      throw new Error(`Treść notatki w chmurze: ${noteText}`);
    }
    console.log('[panel] notatka zapisana w chmurze: Nexus/Notatki/Plan.md');

    // Zmiana tytułu i treści: nowa wersja tego samego pliku pod nową nazwą.
    await app.locator('input[name=note-title]').fill('Plan tygodnia');
    await app.locator('textarea[name=note-text]').fill('# Plan tygodnia\n\n- testy panelu Nexus');
    await app.locator('form.note button[type=submit]').click();
    await expectInPanel(app.locator('.notes .title', {hasText: 'Plan tygodnia'}));
    const renamed = await cloud('GET', `/v1/nodes/${note.id}`);
    const versions = (await cloud('GET', `/v1/nodes/${note.id}/versions`)).items;
    if (renamed.name !== 'Plan tygodnia.md' || versions.length !== 2) {
      throw new Error(`Notatka po zmianie: ${renamed.name}, wersje: ${versions.length}`);
    }
    console.log('[panel] notatka: nowa wersja i nowa nazwa pliku (2 wersje)');

    // Kolekcja: nowa kolekcja i bieżąca karta (strona testowa na pierwszym planie).
    await tab('collections').click();
    await app.locator('input[name=collection-title]').fill('Lektury');
    await app.locator('form.inline button[type=submit]').click();
    await expectInPanel(app.locator('select[name=collection] option', {hasText: 'Lektury'}), 'attached');
    await sitePage.bringToFront();
    await app.locator('button', {hasText: 'Dodaj bieżącą kartę'}).click();
    await expectInPanel(app.locator('.collection .title', {hasText: PAGE_TITLE}), 'attached');
    const collectionFile = await child((await child(nexusFolder.id, 'Kolekcje')).id, 'Lektury.json');
    // Treść pobierana z typem application/json — cloudApi zwraca już obiekt.
    const collection = await cloud('GET', `/v1/nodes/${collectionFile.id}/content`);
    if (collection.title !== 'Lektury' || collection.items?.[0]?.url !== siteUrl) {
      throw new Error(`Dokument kolekcji w chmurze: ${JSON.stringify(collection)}`);
    }
    console.log('[panel] kolekcja zapisana w chmurze: Nexus/Kolekcje/Lektury.json z bieżącą kartą');
    // Wymaganie stron wewnętrznych pod `nexus://`: nexus://collections i nexus://cloud — ten sam interfejs jako pełne strony, z własną sekcją.
    const collectionsPage = await browser.newPage();
    await collectionsPage.goto('chrome://collections/');
    const collectionsApp = collectionsPage.locator('nexus-sidebar-app');
    await collectionsApp.locator('nav button[data-section="collections"][aria-selected="true"]').waitFor({timeout: 30_000});
    await collectionsApp.locator('select[name=collection] option', {hasText: 'Lektury'}).waitFor({state: 'attached', timeout: 30_000});
    const cloudPage = await browser.newPage();
    await cloudPage.goto('chrome://cloud/');
    await cloudPage.locator('nexus-sidebar-app .cloud .title', {hasText: 'raport.txt'}).waitFor({timeout: 30_000});
    console.log('[strony] nexus://collections i nexus://cloud otwierają swoje sekcje');
    console.log('WYNIK POZYTYWNY: panel Nexus — historia, chmura, notatki i kolekcje działają');
  } finally {
    site.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
