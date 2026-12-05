// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/extension-cws.mjs
// Responsibility:   Implements extension-cws.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test wymagania PRD „Rozszerzenia MV3”: rozszerzenie MV3 instalowane z Chrome Web Store. Organizacja w Nexus Account
// wymusza instalację rozszerzenia zasadą ExtensionInstallForcelist (adres aktualizacji CWS); przeglądarka
// zalogowana kontem członka pobiera zasady profilu (łatka 0010) i instaluje rozszerzenie z CWS.
// Wymaga dostępu hosta do chromewebstore.google.com i clients2.google.com.
//
// Użycie: node extension-cws.mjs <chrome> <services/one-sync-server>

import {randomBytes} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {Harness, waitFor} from './harness.mjs';

// uBlock Origin Lite — rozszerzenie Manifest V3 publikowane w Chrome Web Store.
const EXTENSION_ID = 'ddkjiahejlhfcafbddmgiahcphecmpfh';
const CWS_UPDATE_URL = 'https://clients2.google.com/service/update2/crx';

const [chromeBinary, accountService] = process.argv.slice(2);
if (!chromeBinary || !accountService) {
  console.error('Użycie: node extension-cws.mjs <chrome> <services/one-sync-server>');
  process.exit(2);
}

await new Harness('cws').run(async (harness) => {
  const accountUrl = await harness.startAccount(accountService);
  await harness.createAccount();
  const login = await (await fetch(`${accountUrl}/v1/auth/login`, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({identifier: harness.email, password: harness.password, device: {name: 'E2E', platform: 'linux'}}),
  })).json();
  const api = async (method, path, body) => {
    const response = await fetch(`${accountUrl}${path}`, {
      method,
      headers: {'content-type': 'application/json', authorization: `Bearer ${login.tokens.accessToken}`},
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      throw new Error(`${method} ${path}: HTTP ${response.status} ${await response.text()}`);
    }
    return response.json();
  };
  const organization = await api('POST', '/v1/organizations', {name: `Firma ${harness.suffix}`, slug: `firma-${harness.suffix}`});
  await api('PUT', `/v1/organizations/${organization.id}/browser-policies`, {
    ExtensionInstallForcelist: [`${EXTENSION_ID};${CWS_UPDATE_URL}`],
  });
  console.log('[organizacja] wymuszono instalację rozszerzenia z CWS');

  const browser = await harness.launch(chromeBinary, 'firma', [], {allowExtensions: true});
  await harness.signIn(browser, 'firma', `fraza-${randomBytes(8).toString('hex')}`);
  const page = await browser.newPage();
  await page.goto('chrome://extensions');
  const extension = await waitFor('rozszerzenie z CWS zainstalowane', async () => {
    const all = await page.evaluate(() => chrome.developerPrivate.getExtensionsInfo());
    return all.find((item) => item.id === EXTENSION_ID) ?? null;
  }, 180_000);
  // developerPrivate nie podaje wersji manifestu — odczyt z katalogu rozszerzenia w profilu.
  const manifest = JSON.parse(readFileSync(
      join(harness.workDir, 'firma', 'Default', 'Extensions', EXTENSION_ID, `${extension.version}_0`, 'manifest.json'), 'utf8'));
  if (manifest.manifest_version !== 3 || extension.state !== 'ENABLED') {
    throw new Error(`Rozszerzenie: manifest ${manifest.manifest_version}, stan ${extension.state}`);
  }
  console.log(`[przeglądarka] ${extension.name} ${extension.version}: MV3, źródło ${extension.location}, ` +
      `instalacja ${extension.controlledInfo ? 'wymuszona zasadą' : 'użytkownika'}`);

  // Profil firmowy z nazwą organizacji na stronie nowej karty.
  const newtab = await browser.newPage();
  await newtab.goto('chrome://nexus-newtab');
  const label = (await newtab.locator('.profile-kind').textContent({timeout: 30_000})).trim();
  if (!label.includes(organization.name)) {
    throw new Error(`Etykieta profilu na nowej karcie: „${label}”, oczekiwano organizacji „${organization.name}”`);
  }
  console.log(`[przeglądarka] nowa karta: ${label}`);
  console.log('WYNIK POZYTYWNY: rozszerzenie MV3 zainstalowane z Chrome Web Store, profil firmowy widoczny');
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
