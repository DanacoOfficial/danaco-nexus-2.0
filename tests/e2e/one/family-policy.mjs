// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/family-policy.mjs
// Responsibility:   Implements family-policy.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test profilu rodzinnego (BR-4, ADR-0037): rodzic zakłada rodzinę w Nexus Account, zaprasza
// dziecko i ustawia tryb „tylko dozwolone strony”. Przeglądarka zalogowana kontem dziecka pobiera zasady
// profilu: strona dozwolona się otwiera, inna jest zablokowana przez administratora.
//
// Użycie: node family-policy.mjs <chrome> <services/one-sync-server>

import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {Harness, waitFor} from './harness.mjs';

const [chromeBinary, accountService] = process.argv.slice(2);
if (!chromeBinary || !accountService) {
  console.error('Użycie: node family-policy.mjs <chrome> <services/one-sync-server>');
  process.exit(2);
}

function startSite() {
  const server = createServer((request, response) => {
    response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
    response.end(`<!doctype html><title>${request.headers.host}</title><h1>ok</h1>`);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve({server, port: server.address().port})));
}

await new Harness('family').run(async (harness) => {
  const allowed = await startSite();
  const blocked = await startSite();
  try {
    const accountUrl = await harness.startAccount(accountService);
    const api = async (method, path, token, body) => {
      const response = await fetch(`${accountUrl}${path}`, {
        method,
        headers: {
          ...(body === undefined ? {} : {'content-type': 'application/json'}),
          ...(token ? {authorization: `Bearer ${token}`} : {}),
        },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      const text = await response.text();
      if (!response.ok) {
        throw new Error(`${method} ${path}: HTTP ${response.status} ${text}`);
      }
      return text ? JSON.parse(text) : null;
    };
    const login = async (email, password) =>
      (await api('POST', '/v1/auth/login', undefined, {
        identifier: email, password, device: {name: 'E2E', platform: 'linux'},
      })).tokens.accessToken;

    await harness.createAccount('rodzic');
    const parent = {email: harness.email, password: harness.password};
    await harness.createAccount('dziecko');
    const child = {email: harness.email, password: harness.password};

    const parentToken = await login(parent.email, parent.password);
    const childToken = await login(child.email, child.password);
    await api('POST', '/v1/families', parentToken);
    await api('POST', '/v1/families/invitations', parentToken, {email: child.email, role: 'child'});
    const invitationToken = await waitFor('e-mail z zaproszeniem', async () => {
      const query = encodeURIComponent(`to:"${child.email}" subject:"rodziny"`);
      const search = await (await fetch(`${harness.mailApi}/search?query=${query}&limit=1`)).json();
      const latest = search.messages?.[0];
      if (!latest) {
        return null;
      }
      const detail = await (await fetch(`${harness.mailApi}/message/${latest.ID}`)).json();
      return /#token=([\w-]+)/.exec(detail.Text)?.[1] ?? null;
    });
    const family = await api('POST', '/v1/families/invitations/accept', childToken, {token: invitationToken});
    const childId = family.members.find((member) => member.role === 'child').userId;
    await api('PUT', `/v1/families/members/${childId}/settings`, parentToken, {
      mode: 'allowlist',
      allowedSites: [`127.0.0.1:${allowed.port}`],
      blockedSites: [],
      safeSearch: true,
    });
    console.log('[rodzina] rodzic ustawił tryb „tylko dozwolone”');

    // Przeglądarka dziecka: logowanie kontem dziecka, zasady z /v1/browser/profile-policy.
    const browser = await harness.launch(chromeBinary, 'dziecko', ['--vmodule=nexus_policy_service=1']);
    harness.email = child.email;
    harness.password = child.password;
    await harness.signIn(browser, 'dziecko', `fraza-${randomBytes(8).toString('hex')}`);

    const page = await browser.newPage();
    // Zasady działają, gdy strona spoza listy dozwolonych jest blokowana przez administratora.
    const denied = await waitFor('zasady rodzica w przeglądarce', () =>
      page.goto(`http://127.0.0.1:${blocked.port}/`).then(
          () => null, (error) => (String(error).includes('ERR_BLOCKED_BY_ADMINISTRATOR') ? String(error) : null)));
    console.log(`[dziecko] strona spoza listy: ${denied.includes('ERR_BLOCKED_BY_ADMINISTRATOR') ? 'zablokowana' : denied}`);
    // Osobna karta: w zablokowanej karcie wciąż ładuje się strona błędu, która przerwałaby nawigację.
    const allowedPage = await browser.newPage();
    await allowedPage.goto(`http://127.0.0.1:${allowed.port}/`);
    console.log(`[dziecko] strona dozwolona: ${await allowedPage.title()}`);

    // Rodzaj profilu widoczny na stronie nowej karty (lokator Playwrighta przechodzi przez shadow DOM).
    const newtab = await browser.newPage();
    await newtab.goto('chrome://nexus-newtab');
    const label = (await newtab.locator('.profile-kind').textContent({timeout: 30_000})).trim();
    if (!label.includes('rodzin')) {
      throw new Error(`Etykieta profilu na nowej karcie: „${label}”`);
    }
    console.log(`[dziecko] nowa karta: ${label}`);
    console.log('WYNIK POZYTYWNY: zasady profilu rodzinnego obowiązują w przeglądarce dziecka');
  } finally {
    allowed.server.close();
    blocked.server.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
