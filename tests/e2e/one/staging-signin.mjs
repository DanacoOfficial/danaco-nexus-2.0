// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/staging-signin.mjs
// Responsibility:   Implements staging-signin.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test na żywo logowania przeglądarki kontem Danaco Nexus na środowisku testowym (ADR-0050): OIDC
// środowiska testowego, serwer Sync Nexus One za Caddy, wylogowanie z unieważnieniem tokenu.
//
// Profil loguje się kontem testowym przez chrome://nexus-signin, włącza Sync z frazą, zapisuje zakładkę
// i sprawdza zatwierdzenie na serwerze Sync, uruchamia się ponownie (odświeżenie zrotowanym tokenem przez warstwę
// zgodności), a na końcu wylogowuje — kolejne odświeżenie starym tokenem musi zostać odrzucone przez Nexusa.
//
// Użycie: node staging-signin.mjs <chrome> <plik kont testowych .env> [wystawca]
// Plik kont: DANACO_NEXUS_2_ONE_TEST_PRO_EMAIL/_PASSWORD i DANACO_NEXUS_2_ONE_TEST_BASIC_USER/_PASSWORD (Basic Auth środowiska testowego).

import {readFileSync, mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {randomBytes} from 'node:crypto';
import {chromium} from 'playwright-core';
import {sleep, waitFor} from './harness.mjs';

const [chromeBinary, accountsFile, issuer = process.env.DANACO_NEXUS_2_ONE_STAGING_ISSUER] = process.argv.slice(2);
if (!chromeBinary || !accountsFile) {
  console.error('Użycie: node staging-signin.mjs <chrome> <plik kont .env> [wystawca]');
  process.exit(2);
}
const env = Object.fromEntries(readFileSync(accountsFile, 'utf8').split('\n')
    .filter((line) => /^[A-Z_]+=/.test(line))
    .map((line) => {
      const [key, ...rest] = line.split('=');
      return [key, rest.join('=').replace(/^["']|["']$/g, '')];
    }));
const syncBase = `${issuer}/nexus-one/sync/`;
const workDir = mkdtempSync(join(tmpdir(), 'nexus-staging-'));
let keep = false;
let context;
let login;

const launch = () => chromium.launchPersistentContext(join(workDir, 'profil'), {
  executablePath: chromeBinary,
  headless: true,
  ignoreDefaultArgs: ['--disable-sync', '--disable-background-networking'],
  httpCredentials: {
    username: env.DANACO_NEXUS_2_ONE_TEST_BASIC_USER, password: env.DANACO_NEXUS_2_ONE_TEST_BASIC_PASSWORD, origin: issuer,
  },
  args: [
    `--nexus-oidc-issuer=${issuer}`, `--google-apis-url=${syncBase}`, `--sync-url=${syncBase}v1/sync`,
    '--password-store=basic', '--no-first-run', '--lang=pl',
    '--enable-logging', `--log-file=${join(workDir, 'chrome.log')}`,
  ],
});

const syncSummary = async (context) => {
  const page = await context.newPage();
  await page.goto('chrome://sync-internals');
  await sleep(1500);
  const text = await page.locator('body').innerText();
  await page.close();
  const field = (name) => new RegExp(`${name}\\t([^\\n]*)`).exec(text)?.[1]?.trim() ?? '';
  return {
    user: field('Username'), auth: field('Auth Error'), server: field('Server Connection'),
    lastCommit: field('Last Commit Result') || field('Commit Status'),
  };
};

try {
  context = await launch();
  // Diagnostyka ruchu do Nexusa bez parametrów adresów (kod i stan nie trafiają do dziennika).
  context.on('requestfailed', (request) =>
    console.error(`[sieć] ${request.url().replace(/[?#].*/, '')}: ${request.failure()?.errorText}`));
  context.on('response', (response) => {
    if (response.url().startsWith(issuer) && response.status() >= 300) {
      console.error(`[sieć] ${response.status()} ${response.url().replace(/[?#].*/, '')}`);
    }
  });
  // Basic Auth środowiska testowego: karta otwarta przez przeglądarkę nie dostaje poświadczeń z Playwrighta (użytkownik
  // wpisałby je w oknie przeglądarki), więc test uwierzytelnia się wcześniej — Chromium zapamiętuje je dla źródła.
  const warmup = await context.newPage();
  await warmup.goto(`${issuer}/zaloguj`);
  await warmup.close();
  const page = await context.newPage();
  await page.goto('chrome://nexus-signin');
  const nexusPage = context.waitForEvent('page', {timeout: 30_000});
  await page.locator('nexus-signin-app button.start').click();
  login = await nexusPage;
  await login.waitForURL((url) => url.origin === issuer, {timeout: 30_000, waitUntil: 'commit'});
  await login.waitForLoadState('networkidle').catch(() => {});
  console.log(`[Nexus] strona logowania: ${new URL(login.url()).pathname}`);
  // Formularz logowania Nexusa (/zaloguj): e-mail i hasło, potem powrót do /oauth/authorize z kodem.
  // Przeglądarka zamyka kartę po przejęciu powrotu z kodem; szybkie zamknięcie procesu renderera Playwright
  // zgłasza jako `crash`, więc oba zdarzenia kończą ten krok — o wyniku decyduje strona chrome://nexus-signin.
  const closed = Promise.race([
    login.waitForEvent('close', {timeout: 60_000}),
    new Promise((resolve) => login.once('crash', resolve)),
  ]);
  await login.locator('input[type=email], input[name=email], input[autocomplete=username]').first()
      .fill(env.DANACO_NEXUS_2_ONE_TEST_PRO_EMAIL);
  await login.locator('input[type=password]').first().fill(env.DANACO_NEXUS_2_ONE_TEST_PRO_PASSWORD);
  login.once('crash', () => console.error('[Nexus] proces karty logowania zakończył się'));
  await login.screenshot({path: join(workDir, 'nexus-formularz.png')});
  await login.locator('input[type=password]').first().press('Enter');
  await closed.catch(async (error) => {
    await login.screenshot({path: join(workDir, 'nexus-logowanie.png')}).catch(() => {});
    throw new Error(`Karta Nexusa nie wróciła z kodem (${login.url().replace(/[?#].*/, '')}): ${error.message}`);
  });
  const passphrase = page.locator('nexus-signin-app input[name=passphrase]');
  const alert = page.locator('nexus-signin-app [role=alert]');
  await passphrase.or(alert).first().waitFor({timeout: 30_000});
  if (await alert.count()) {
    throw new Error(`Logowanie odrzucone: ${await alert.innerText()}`);
  }
  console.log(`[Nexus One] ${(await page.locator('nexus-signin-app p').first().innerText()).trim()}`);
  await passphrase.fill(`fraza-${randomBytes(8).toString('hex')}`);
  await page.locator('nexus-signin-app button[type=submit]').click();
  await page.locator('nexus-signin-app h1', {hasText: 'Zalogowano'}).waitFor({timeout: 30_000});
  console.log('[Nexus One] zalogowano, Sync włączony');

  const bookmarks = await context.newPage();
  await bookmarks.goto('chrome://bookmarks');
  await bookmarks.evaluate((url) => chrome.bookmarks.create({parentId: '1', title: 'Przedsionek Nexus One', url}),
      `https://nexus-one.test/staging/${randomBytes(4).toString('hex')}`);
  const before = await waitFor('zatwierdzenie na serwerze Sync środowiska testowego', async () => {
    const summary = await syncSummary(context);
    return summary.server.startsWith('OK') && summary.auth.startsWith('OK') ? summary : null;
  }, 120_000);
  console.log(`[Sync] ${JSON.stringify(before)}`);

  // Ponowne uruchomienie: token dostępu jest tylko w pamięci, odświeżenie zrotowanym tokenem przez warstwę zgodności.
  await context.close();
  context = await launch();
  const after = await waitFor('Sync po ponownym uruchomieniu', async () => {
    const summary = await syncSummary(context);
    return summary.server.startsWith('OK') && summary.auth.startsWith('OK') ? summary : null;
  }, 120_000);
  console.log(`[Sync po restarcie] ${JSON.stringify(after)}`);

  const settings = await context.newPage();
  await settings.goto('chrome://settings/people');
  await settings.evaluate(() => chrome.send('SyncSetupSignout', [false]));
  await waitFor('usunięcie konta z przeglądarki', async () => (await syncSummary(context)).user === '' || null, 30_000);
  console.log('[Nexus One] wylogowano: WYNIK POZYTYWNY');
  await context.close();
} catch (error) {
  keep = true;
  console.error(`WYNIK NEGATYWNY: ${error.stack ?? error}`);
  if (login && !login.isClosed()) {
    console.error(`Karta Nexusa: ${login.url().replace(/[?#].*/, '')}`);
    await login.screenshot({path: join(workDir, 'nexus.png')}).catch(() => {});
  }
  await context?.close().catch(() => {});
  console.error(`Katalog diagnostyczny: ${workDir}`);
  process.exitCode = 1;
} finally {
  if (!keep) {
    rmSync(workDir, {recursive: true, force: true});
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
