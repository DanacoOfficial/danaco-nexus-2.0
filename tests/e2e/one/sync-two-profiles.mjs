// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/sync-two-profiles.mjs
// Responsibility:   Implements sync-two-profiles.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test kontroli serwera Sync i współpracy z przeglądarką (wymagania PRD „Workspaces”, „Menedżer haseł i passkeys
// zsynchronizowane E2E”, „Typy” synchronizowanych danych i „Hasła i dane wrażliwe szyfrowane po stronie klienta”) oraz logowania kontem Danaco Nexus
// (ADR-0042, ADR-0050):
// dwa profile przeglądarki synchronizują zakładkę, hasło, ustawienie, otwarte karty i workspace przez serwer Sync
// Nexus One z tokenami dostawcy OIDC Nexusa.
//
// Oba profile logują się na chrome://nexus-signin tym samym kontem Nexusa (OIDC z PKCE) i frazą synchronizacji;
// profil A najpierw odmawia zgody. Na końcu profil B startuje ponownie: dalsza synchronizacja wymaga zapisanego
// zrotowanego tokenu odświeżania (łatka 0015), a dostawca nie może odnotować ponownego użycia tokenu. Wylogowanie
// profilu A unieważnia jego token u dostawcy (warstwa zgodności `o/oauth2/revoke`).
//
// Użycie: node sync-two-profiles.mjs <ścieżka do binarki chrome> <katalog services/one-sync-server>
// Wymaga zmiennej środowiska DANACO_NEXUS_2_ONE_E2E_PASSWORD (hasło konta testowego).

import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {Harness, sleep, waitFor} from './harness.mjs';

const [chromeBinary, accountService] = process.argv.slice(2);
if (!chromeBinary || !accountService) {
  console.error('Użycie: node sync-two-profiles.mjs <chrome> <services/one-sync-server>');
  process.exit(2);
}

await new Harness('f5').run(async (harness) => {
  await harness.startNexusSync(accountService);
  harness.createNexusAccount();
  const passphrase = `fraza-${randomBytes(8).toString('hex')}`;
  const profileA = await harness.launch(chromeBinary, 'profile-a');
  let profileB = await harness.launch(chromeBinary, 'profile-b');
  try {
    // Odmowa zgody u Nexusa: strona logowania pokazuje komunikat i pozwala spróbować ponownie.
    const denied = await profileA.newPage();
    await denied.goto('chrome://nexus-signin');
    await harness.authorizeInNexus(profileA, denied, 'deny');
    const deniedAlert = denied.locator('nexus-signin-app [role=alert]');
    await deniedAlert.waitFor({timeout: 30_000});
    console.log(`[A] odmowa zgody: ${await deniedAlert.innerText()}`);
    await denied.close();

    await harness.signIn(profileA, 'A', passphrase);
    await harness.signIn(profileB, 'B', passphrase);

    const title = `Nexus F5 ${harness.suffix}`;
    const url = `https://nexus-one.test/f5/${harness.suffix}`;
    const bookmarksA = await profileA.newPage();
    await bookmarksA.goto('chrome://bookmarks');
    await bookmarksA.evaluate(
        ({title, url}) => chrome.bookmarks.create({parentId: '1', title, url}), {title, url});
    console.log('[A] dodano zakładkę');

    const bookmarksB = await profileB.newPage();
    await bookmarksB.goto('chrome://bookmarks');
    const found = await waitFor('zakładka w profilu B', async () => {
      const results = await bookmarksB.evaluate((query) => chrome.bookmarks.search(query), url);
      return results.length > 0 ? results[0] : null;
    }, 120_000);
    if (found.title !== title) {
      throw new Error(`Zakładka w B ma tytuł „${found.title}”, oczekiwano „${title}”`);
    }
    console.log('[B] zakładka zsynchronizowana');

    // Menedżer haseł i passkeys synchronizowane E2E: hasło zapisane w A trafia do B zaszyfrowane frazą synchronizacji.
    const username = `uzytkownik-${harness.suffix}`;
    const passwordsA = await profileA.newPage();
    await passwordsA.goto('chrome://password-manager/passwords');
    await passwordsA.evaluate(
        (username) => chrome.passwordsPrivate.addPassword({
          url: 'https://konto.nexus-one.test/', username, password: process.env.DANACO_NEXUS_2_ONE_E2E_PASSWORD, note: '', useAccountStore: false,
        }), username);
    console.log('[A] zapisano hasło');

    const passwordsB = await profileB.newPage();
    await passwordsB.goto('chrome://password-manager/passwords');
    await waitFor('hasło w profilu B', async () => {
      const groups = await passwordsB.evaluate(() => chrome.passwordsPrivate.getCredentialGroups());
      return groups.some((group) => group.entries.some((entry) => entry.username === username)) || null;
    }, 240_000);
    console.log('[B] hasło zsynchronizowane');

    // Szyfrowanie po stronie klienta (serwer nie zna treści): synchronizowane ustawienie (przycisk strony głównej) z A obowiązuje w B.
    const settingsA = await profileA.newPage();
    await settingsA.goto('chrome://settings/appearance');
    await settingsA.evaluate(() => chrome.settingsPrivate.setPref('browser.show_home_button', true));
    console.log('[A] włączono przycisk strony głównej');
    const settingsB = await profileB.newPage();
    await settingsB.goto('chrome://settings/appearance');
    await waitFor('ustawienie w profilu B', async () =>
      (await settingsB.evaluate(() => chrome.settingsPrivate.getPref('browser.show_home_button'))).value === true || null,
    120_000);
    console.log('[B] ustawienie zsynchronizowane');

    // Typy synchronizowanych danych: otwarte karty — strona otwarta w A widoczna w B na liście kart z innych urządzeń.
    const tabTitle = `Karta Nexus ${harness.suffix}`;
    const tabServer = createServer((request, response) => {
      response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
      response.end(`<!doctype html><title>${tabTitle}</title><h1>karta</h1>`);
    });
    await new Promise((resolve) => tabServer.listen(0, '127.0.0.1', resolve));
    const tabA = await profileA.newPage();
    await tabA.goto(`http://127.0.0.1:${tabServer.address().port}/karta`);
    const syncedTabs = await profileB.newPage();
    await waitFor('karta z profilu A w profilu B', async () => {
      await syncedTabs.goto('chrome://history/syncedTabs');
      const text = await syncedTabs.evaluate(() => {
        const parts = [];
        const walk = (root) => {
          for (const node of root.childNodes) {
            if (node.nodeType === Node.TEXT_NODE) {
              parts.push(node.textContent);
            }
            if (node.shadowRoot) {
              walk(node.shadowRoot);
            }
            walk(node);
          }
        };
        walk(document.body);
        return parts.join(' ');
      });
      return text.includes(tabTitle) || null;
    }, 180_000);
    console.log('[B] karta z profilu A widoczna');

    // Wymaganie Workspaces (grupy kart synchronizowane): workspace (zapisana grupa kart) z profilu A dostępny w profilu B.
    const workspaceTitle = `Workspace ${harness.suffix}`;
    const workspacesA = await profileA.newPage();
    await workspacesA.goto('chrome://nexus-workspaces/');
    const appA = workspacesA.locator('nexus-workspaces-app');
    await appA.locator('input[name=title]').fill(workspaceTitle);
    await appA.locator('button[type=submit]').click();
    await appA.locator('li.workspace', {hasText: workspaceTitle}).waitFor({timeout: 30_000});
    console.log('[A] zapisano workspace');
    const workspacesB = await profileB.newPage();
    await waitFor('workspace z profilu A w profilu B', async () => {
      await workspacesB.goto('chrome://nexus-workspaces/');
      const item = workspacesB.locator('nexus-workspaces-app li.workspace', {hasText: workspaceTitle});
      return (await item.count()) > 0 || null;
    }, 180_000);
    tabServer.close();
    console.log('[B] workspace zsynchronizowany');

    // Ponowne uruchomienie profilu B: tokeny dostępu są tylko w pamięci, więc przeglądarka odświeża je zapisanym
    // tokenem odświeżania — musi to być token po rotacji, inaczej Nexus unieważni urządzenie.
    const refreshesBefore = harness.oidc.stats.refreshes;
    await profileB.close();
    harness.contexts.splice(harness.contexts.indexOf(profileB), 1);
    profileB = await harness.launch(chromeBinary, 'profile-b');
    const afterRestart = `Po restarcie ${harness.suffix}`;
    await bookmarksA.evaluate(
        ({title, url}) => chrome.bookmarks.create({parentId: '1', title, url}), {title: afterRestart, url: `${url}/restart`});
    const bookmarksB2 = await profileB.newPage();
    await bookmarksB2.goto('chrome://bookmarks');
    await waitFor('zakładka po restarcie profilu B', async () =>
      (await bookmarksB2.evaluate((query) => chrome.bookmarks.search(query), afterRestart)).length > 0 || null,
    120_000);
    const {stats} = harness.oidc;
    console.log(`[OIDC] autoryzacje ${stats.authorizations}, wymiany kodu ${stats.exchanges}, ` +
        `odświeżenia ${stats.refreshes} (po restarcie +${stats.refreshes - refreshesBefore}), ponowne użycia ${stats.reuses}`);
    if (stats.reuses !== 0 || stats.exchanges !== 2 || stats.refreshes <= refreshesBefore) {
      throw new Error('Rotacja tokenów odświeżania: oczekiwano 2 wymian kodu, odświeżeń po restarcie i 0 ponownych użyć');
    }
    console.log('[B] synchronizacja po restarcie');

    // „Wyłącz” w ustawieniach profilu A usuwa konto z przeglądarki i unieważnia jego token w Nexusie (bez karty
    // wylogowania Google, ADR-0050).
    const settingsPeople = await profileA.newPage();
    await settingsPeople.goto('chrome://settings/people');
    await settingsPeople.evaluate(() => chrome.send('SyncSetupSignout', [false]));
    await waitFor('unieważnienie tokenu profilu A w Nexusie', () => harness.oidc.stats.revocations > 0 || null, 30_000);
    if (profileA.pages().some((page) => page.url().includes('accounts.google.com'))) {
      throw new Error('Wylogowanie otworzyło kartę Google');
    }
    console.log('[A] wylogowano, token unieważniony w Nexusie: WYNIK POZYTYWNY');
  } catch (error) {
    for (const query of [
      'select count(*) as konta_sync from sync_accounts',
      'select count(*) as encje, count(distinct data_type) as typy from sync_entities',
    ]) {
      try {
        console.error(harness.sql(query));
      } catch (queryError) {
        console.error(`zapytanie diagnostyczne: ${queryError}`);
      }
    }
    for (const [label, context] of [['A', profileA], ['B', profileB]]) {
      try {
        const page = await context.newPage();
        await page.goto('chrome://sync-internals');
        await sleep(1000);
        console.error(`--- chrome://sync-internals (${label}) ---\n${(await page.locator('body').innerText()).slice(0, 4000)}`);
      } catch {
        // Diagnostyka najlepszym wysiłkiem.
      }
    }
    throw error;
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
