// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/harness.mjs
// Responsibility:   Implements harness.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — wspólne środowisko testów E2E na zbudowanej binarce: kontenery (podman), usługi Nexus z katalogów
// `dist`, konto testowe z potwierdzonym e-mailem, instancje przeglądarki i logowanie na chrome://nexus-signin.
// `startNexusSync` uruchamia układ docelowy (ADR-0042, ADR-0050): dostawca OIDC Danaco Nexus (dublet z
// `nexus-oidc.mjs`) i serwer Sync Nexus One (`dist/sync-main.js`); logowanie przeglądarki idzie przez OIDC.

import {spawn, execFileSync} from 'node:child_process';
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {randomBytes} from 'node:crypto';
import {chromium} from 'playwright-core';
import {NexusOidcProvider} from './nexus-oidc.mjs';

export const run = (command, args) => execFileSync(command, args, {encoding: 'utf8'}).trim();
export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function waitFor(description, probe, timeoutMs = 60_000) {
  const deadline = Date.now() + timeoutMs;
  let lastError;
  while (Date.now() < deadline) {
    try {
      const value = await probe();
      if (value) {
        return value;
      }
    } catch (error) {
      lastError = error;
    }
    await sleep(500);
  }
  throw new Error(`Przekroczono czas: ${description}${lastError ? ` (${lastError})` : ''}`);
}

const freePort = () => 18000 + Math.floor(Math.random() * 2000);

export class Harness {
  constructor(label) {
    this.label = label;
    this.suffix = randomBytes(4).toString('hex');
    this.containers = [];
    this.processes = [];
    this.contexts = [];
    this.workDir = mkdtempSync(join(tmpdir(), `nexus-${label}-`));
    this.keepWorkDir = false;
  }

  container(image, args, command = []) {
    const name = `nexus-${this.label}-${this.suffix}-${this.containers.length}`;
    run('podman', ['run', '-d', '--rm', '--name', name, ...args, image, ...command]);
    this.containers.push(name);
    return name;
  }

  port(name, inner) {
    return Number(run('podman', ['port', name, `${inner}/tcp`]).split(':').pop());
  }

  async service(description, cwd, env, entry = 'dist/main.js') {
    const port = freePort();
    const url = `http://127.0.0.1:${port}`;
    const child = spawn('node', [entry], {
      cwd,
      env: {...process.env, NODE_ENV: 'production', DANACO_NEXUS_2_REGION: 'local', LOG_LEVEL: 'warn', PORT: String(port), ...env(url)},
      stdio: ['ignore', 'inherit', 'inherit'],
    });
    this.processes.push(child);
    await waitFor(description, async () => (await fetch(`${url}/health/ready`)).ok);
    return url;
  }

  async startPostgres() {
    this.postgres = this.container('docker.io/library/postgres:17-alpine', [
      '-e', 'POSTGRES_PASSWORD=nexus', '-e', 'POSTGRES_DB=nexus', '-p', '127.0.0.1::5432',
    ]);
    await waitFor('PostgreSQL', () => run('podman', ['exec', this.postgres, 'pg_isready', '-U', 'postgres']).includes('accepting'));
    this.postgresPort = this.port(this.postgres, 5432);
  }

  // Dostawca OIDC Danaco Nexus (dublet testowy) i serwer Sync Nexus One z `services/one-sync-server` w trybie Sync.
  async startNexusSync(accountService) {
    await this.startPostgres();
    this.oidc = new NexusOidcProvider();
    this.issuer = await this.oidc.start();
    const secretFile = join(this.workDir, 'sync-sekret');
    writeFileSync(secretFile, randomBytes(32).toString('hex'), {mode: 0o600});
    this.syncServerUrl = await this.service('nexus-one-sync', accountService, () => ({
      DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL: `postgres://postgres:nexus@127.0.0.1:${this.postgresPort}/nexus`,
      DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: `local:${randomBytes(32).toString('base64')}`,
      DANACO_NEXUS_2_ISSUER: this.issuer,
      DANACO_NEXUS_2_ONE_SYNC_SEKRET_FILE: secretFile,
      // Krótki interwał odpytywania Sync (ADR-0041): zmiany z drugiego profilu przychodzą w ciągu kilkunastu sekund.
      SYNC_POLL_INTERVAL_SECONDS: '20',
    }), 'dist/sync-main.js');
    return this.syncServerUrl;
  }

  // Konto Nexusa u dostawcy OIDC; logowanie przeglądarki przez `signIn`.
  createNexusAccount(name = this.label, plan = 'pro') {
    this.email = `${name}-${this.suffix}@nexus.local`;
    return this.oidc.addAccount({email: this.email, plan});
  }

  // PostgreSQL (baza na usługę), Redis, Mailpit i Nexus Account; zwraca adresy i dane dostępowe.
  async startAccount(accountService) {
    await this.startPostgres();
    const redis = this.container('docker.io/library/redis:7-alpine', ['-p', '127.0.0.1::6379']);
    const mailpit = this.container('docker.io/axllent/mailpit:v1.31.3', ['-p', '127.0.0.1::1025', '-p', '127.0.0.1::8025']);
    this.mailApi = `http://127.0.0.1:${this.port(mailpit, 8025)}/api/v1`;
    await waitFor('Mailpit', async () => (await fetch(`${this.mailApi}/info`)).ok);
    this.accountUrl = await this.service('nexus-account', accountService, (url) => ({
      PUBLIC_URL: url,
      PORTAL_ORIGIN: url,
      DATABASE_URL: `postgres://postgres:nexus@127.0.0.1:${this.postgresPort}/nexus`,
      REDIS_URL: `redis://127.0.0.1:${this.port(redis, 6379)}`,
      DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: `local:${randomBytes(32).toString('base64')}`,
      SMTP_URL: `smtp://127.0.0.1:${this.port(mailpit, 1025)}`,
      MAIL_FROM: 'Nexus <no-reply@nexus.local>',
      WEBAUTHN_RP_ID: '127.0.0.1',
      WEBAUTHN_ORIGINS: url,
      CLOUD_INTERNAL_URL: 'http://127.0.0.1:9',
      PWNED_PASSWORDS_URL: 'disabled',
      // Krótki interwał odpytywania Sync (ADR-0041): zmiany z drugiego profilu przychodzą w ciągu kilkunastu sekund.
      SYNC_POLL_INTERVAL_SECONDS: '20',
    }));
    return this.accountUrl;
  }

  // Osobna baza PostgreSQL dla kolejnej usługi Nexus.
  database(name) {
    run('podman', ['exec', this.postgres, 'psql', '-U', 'postgres', '-c', `create database ${name}`]);
    return `postgres://postgres:nexus@127.0.0.1:${this.postgresPort}/${name}`;
  }

  // Nexus Cloud jak w produkcji: MinIO z kluczem KMS (SSE-S3), ClamAV i baza PostgreSQL z `startAccount`.
  async startCloud(cloudService) {
    const minioUser = 'nexus-e2e';
    const minioPassword = `nexus-${randomBytes(12).toString('hex')}`;
    const bucket = 'nexus-e2e';
    const minio = this.container('cgr.dev/chainguard/minio:latest', [
      '-e', `MINIO_ROOT_USER=${minioUser}`, '-e', `MINIO_ROOT_PASSWORD=${minioPassword}`,
      '-e', `MINIO_KMS_SECRET_KEY=nexus-e2e-key:${randomBytes(32).toString('base64')}`, '-p', '127.0.0.1::9000',
    ], ['server', '/tmp/data']);
    const clamav = this.container('docker.io/clamav/clamav:stable', [
      '-e', 'CLAMAV_NO_FRESHCLAMD=true', '-e', 'CLAMAV_NO_MILTERD=true', '-p', '127.0.0.1::3310',
    ]);
    const s3Endpoint = `http://127.0.0.1:${this.port(minio, 9000)}`;
    await waitFor('MinIO', async () => (await fetch(`${s3Endpoint}/minio/health/ready`)).ok);
    // Zasobnik tworzy klient S3 z zależności usługi Cloud (w produkcji zasobnik zakłada infrastruktura).
    const {S3Client, CreateBucketCommand} = createRequire(join(cloudService, 'package.json'))('@aws-sdk/client-s3');
    const s3 = new S3Client({
      endpoint: s3Endpoint, region: 'us-east-1', forcePathStyle: true,
      credentials: {accessKeyId: minioUser, secretAccessKey: minioPassword},
    });
    await s3.send(new CreateBucketCommand({Bucket: bucket}));
    s3.destroy();
    await waitFor('ClamAV', () => run('podman', ['exec', clamav, 'clamdscan', '--ping', '1']).includes('PONG'), 300_000);
    this.cloudUrl = await this.service('nexus-cloud', cloudService, (url) => ({
      PUBLIC_URL: url,
      DATABASE_URL: this.database('nexus_cloud'),
      ACCOUNT_ISSUER: this.accountUrl,
      ACCOUNT_JWKS_URL: `${this.accountUrl}/.well-known/jwks.json`,
      ACCOUNT_INTERNAL_URL: this.accountUrl,
      S3_ENDPOINT: s3Endpoint,
      S3_BUCKET: bucket,
      S3_ACCESS_KEY_ID: minioUser,
      S3_SECRET_ACCESS_KEY: minioPassword,
      CLAMAV_HOST: '127.0.0.1',
      CLAMAV_PORT: String(this.port(clamav, 3310)),
    }));
    return this.cloudUrl;
  }

  // Token dostępu bieżącego konta testowego (API usług bez przeglądarki).
  async accessToken() {
    const response = await fetch(`${this.accountUrl}/v1/auth/login`, {
      method: 'POST',
      headers: {'content-type': 'application/json'},
      body: JSON.stringify({identifier: this.email, password: this.password, device: {name: 'E2E', platform: 'linux'}}),
    });
    if (!response.ok) {
      throw new Error(`Logowanie API: HTTP ${response.status} ${await response.text()}`);
    }
    return (await response.json()).tokens.accessToken;
  }

  // Żądanie do API Nexus Cloud z tokenem konta testowego; odpowiedź JSON albo treść pliku jako tekst.
  async cloudApi(method, path, body, contentType = 'application/json') {
    this.cloudToken ??= await this.accessToken();
    const response = await fetch(`${this.cloudUrl}${path}`, {
      method,
      headers: {
        authorization: `Bearer ${this.cloudToken}`,
        ...(body === undefined ? {} : {'content-type': contentType}),
      },
      body: body === undefined ? undefined : (contentType === 'application/json' ? JSON.stringify(body) : body),
    });
    if (!response.ok) {
      throw new Error(`${method} ${path}: HTTP ${response.status} ${await response.text()}`);
    }
    return response.headers.get('content-type')?.includes('json') ? response.json() : response.text();
  }

  // Węzeł `name` w folderze `parentId` Nexus Cloud (null — folder główny).
  async cloudChild(parentId, name) {
    const list = await this.cloudApi('GET', `/v1/nodes${parentId ? `?parentId=${parentId}` : ''}`);
    return list.items.find((node) => node.name === name);
  }

  // Konto testowe z potwierdzonym adresem e-mail (`name` rozróżnia kilka kont w jednym teście).
  async createAccount(name = this.label) {
    this.email = `${name}-${this.suffix}@nexus.local`;
    this.password = `Haslo-Testowe-${this.suffix}!`;
    const registered = await fetch(`${this.accountUrl}/v1/auth/register`, {
      method: 'POST',
      headers: {'content-type': 'application/json'},
      body: JSON.stringify({email: this.email, password: this.password, displayName: 'Test', locale: 'pl'}),
    });
    if (!registered.ok) {
      throw new Error(`Rejestracja: HTTP ${registered.status} ${await registered.text()}`);
    }
    const token = await waitFor('e-mail weryfikacyjny', async () => {
      const query = encodeURIComponent(`to:"${this.email}"`);
      const search = await (await fetch(`${this.mailApi}/search?query=${query}&limit=1`)).json();
      const latest = search.messages?.[0];
      if (!latest) {
        return null;
      }
      const detail = await (await fetch(`${this.mailApi}/message/${latest.ID}`)).json();
      return /#token=([\w-]+)/.exec(detail.Text)?.[1] ?? null;
    });
    const verified = await fetch(`${this.accountUrl}/v1/auth/verify-email`, {
      method: 'POST',
      headers: {'content-type': 'application/json'},
      body: JSON.stringify({token}),
    });
    if (!verified.ok) {
      throw new Error(`Weryfikacja e-mail: HTTP ${verified.status}`);
    }
  }

  // Instancja przeglądarki z adresami usług Nexus wskazującymi środowisko testowe (ADR-0026).
  async launch(chromeBinary, profile, extraArgs = [], {allowExtensions = false, headless = true} = {}) {
    const context = await chromium.launchPersistentContext(join(this.workDir, profile), {
      executablePath: chromeBinary,
      // Okno na serwerze X (Xvfb) potrzebne tylko testom zdarzeń systemowych, np. skrótów klawiszowych.
      headless,
      // Okno bez emulacji rozmiaru strony: układ strony odpowiada rzeczywistemu oknu (np. z otwartym panelem bocznym).
      ...(headless ? {} : {viewport: null}),
      // Playwright domyślnie wyłącza synchronizację i ruch w tle — testy sprawdzają właśnie usługi Nexus.
      // Ekran wyboru wyszukiwarki i tak wyłącza --no-first-run; test search-choice przywraca go przełącznikiem.
      ignoreDefaultArgs: [
        '--disable-sync', '--disable-background-networking', '--disable-search-engine-choice-screen',
        // Test rozszerzeń (wymaganie PRD „Rozszerzenia MV3”) potrzebuje instalacji z Chrome Web Store.
        ...(allowExtensions ? ['--disable-extensions', '--disable-component-update'] : []),
      ],
      args: [
        // Warstwa zgodności tokenów Chromium (`oauth2/v4/token`) leży w serwerze Sync (ADR-0050).
        ...(this.oidc ? [
          `--google-apis-url=${this.syncServerUrl}/`,
          `--sync-url=${this.syncServerUrl}/v1/sync`,
          `--nexus-oidc-issuer=${this.issuer}`,
        ] : [
          `--google-apis-url=${this.accountUrl}`,
          `--sync-url=${this.accountUrl}/v1/sync`,
        ]),
        '--password-store=basic',
        '--no-first-run',
        // Język interfejsu niezależny od hosta: asercje na polskich tekstach stron Nexus (ADR-0035).
        '--lang=pl',
        '--enable-logging',
        `--log-file=${join(this.workDir, `${profile}.chrome.log`)}`,
        '--v=0',
        ...extraArgs,
      ],
    });
    this.contexts.push(context);
    return context;
  }

  // Strona logowania Nexusa otwarta przez „Zaloguj kontem Nexus” na chrome://nexus-signin (OIDC, ADR-0050).
  async authorizeInNexus(context, page, decision, email = this.email) {
    // Zdarzenie `page` przychodzi, zanim karta przejdzie pod adres Nexusa.
    const nexusPage = context.waitForEvent('page', {timeout: 30_000});
    await page.locator('nexus-signin-app button.start').click();
    const login = await nexusPage;
    await login.waitForURL((url) => url.href.startsWith(`${this.issuer}/oauth/authorize`), {timeout: 30_000});
    await login.locator('input[name=email]').fill(email);
    const closed = login.waitForEvent('close', {timeout: 30_000});
    await login.locator(`button[value=${decision}]`).click();
    // Przeglądarka przejmuje powrót z kodem i zamyka kartę logowania Nexusa.
    await closed;
  }

  async signIn(context, profile, passphrase) {
    if (!this.oidc) {
      throw new Error('Logowanie przeglądarki idzie przez OIDC Danaco Nexus (ADR-0050) — uruchom startNexusSync. ' +
          'Testy na usługach Nexus Account/Cloud/Copilot czekają na przepisanie na API Nexusa (E2–E6).');
    }
    const page = await context.newPage();
    await page.goto('chrome://nexus-signin');
    await this.authorizeInNexus(context, page, 'allow');
    const passphraseInput = page.locator('nexus-signin-app input[name=passphrase]');
    const loginAlert = page.locator('nexus-signin-app [role=alert]');
    await passphraseInput.or(loginAlert).first().waitFor({timeout: 30_000});
    if (await loginAlert.count()) {
      throw new Error(`[${profile}] logowanie odrzucone: ${await loginAlert.innerText()}`);
    }
    await passphraseInput.fill(passphrase);
    await page.locator('nexus-signin-app button[type=submit]').click();
    const done = page.locator('nexus-signin-app h1', {hasText: 'Zalogowano'});
    const alert = page.locator('nexus-signin-app [role=alert]');
    await done.or(alert).first().waitFor({timeout: 30_000});
    if (await alert.count()) {
      throw new Error(`[${profile}] strona logowania zgłosiła błąd: ${await alert.innerText()}`);
    }
    console.log(`[${profile}] zalogowano na chrome://nexus-signin`);
    return page;
  }

  sql(query) {
    return run('podman', ['exec', this.postgres, 'psql', '-U', 'postgres', '-d', 'nexus', '-c', query]);
  }

  async cleanup() {
    for (const context of this.contexts) {
      await context.close().catch(() => undefined);
    }
    this.oidc?.stop();
    for (const child of this.processes) {
      child.kill('SIGTERM');
    }
    for (const name of this.containers) {
      try {
        run('podman', ['stop', '-t', '2', name]);
      } catch {
        // Kontener mógł już zakończyć pracę.
      }
    }
    if (this.keepWorkDir) {
      console.error(`Katalog diagnostyczny (profile, logi przeglądarki): ${this.workDir}`);
    } else {
      rmSync(this.workDir, {recursive: true, force: true});
    }
  }

  // Uruchamia test: sukces kończy się kodem 0, błąd — diagnostyką, zachowanym katalogiem i kodem 1.
  async run(body) {
    try {
      await body(this);
      await this.cleanup();
    } catch (error) {
      console.error(`WYNIK NEGATYWNY: ${error.stack ?? error}`);
      this.keepWorkDir = true;
      await this.cleanup();
      process.exit(1);
    }
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
