// Nexus One — test bramki F5: dwa profile przeglądarki synchronizują zakładkę przez Nexus Account.
//
// Uruchamia lokalnie: PostgreSQL, Redis i Mailpit (podman), usługę nexus-account (dist) oraz dwie instancje
// przeglądarki z osobnymi katalogami profili. Oba profile logują się na chrome://nexus-signin tym samym kontem
// i frazą synchronizacji; zakładka dodana w profilu A musi pojawić się w profilu B.
//
// Użycie: node sync-two-profiles.mjs <ścieżka do binarki chrome> <katalog nexus-account/service>

import {spawn, execFileSync} from 'node:child_process';
import {mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {randomBytes} from 'node:crypto';
import {chromium} from 'playwright-core';

const [chromeBinary, accountService] = process.argv.slice(2);
if (!chromeBinary || !accountService) {
  console.error('Użycie: node sync-two-profiles.mjs <chrome> <nexus-account/service>');
  process.exit(2);
}

const run = (command, args) => execFileSync(command, args, {encoding: 'utf8'}).trim();
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const suffix = randomBytes(4).toString('hex');
const containers = [];
const processes = [];
const workDir = mkdtempSync(join(tmpdir(), 'nexus-f5-'));
let keepWorkDir = false;

function container(image, args) {
  const name = `nexus-f5-${suffix}-${containers.length}`;
  run('podman', ['run', '-d', '--rm', '--name', name, ...args, image]);
  containers.push(name);
  return name;
}

function port(name, inner) {
  return Number(run('podman', ['port', name, `${inner}/tcp`]).split(':').pop());
}

async function waitFor(description, probe, timeoutMs = 60_000) {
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

async function cleanup() {
  for (const child of processes) {
    child.kill('SIGTERM');
  }
  for (const name of containers) {
    try {
      run('podman', ['stop', '-t', '2', name]);
    } catch {
      // Kontener mógł już zakończyć pracę.
    }
  }
  if (keepWorkDir) {
    console.error(`Katalog diagnostyczny (profile, logi przeglądarki): ${workDir}`);
  } else {
    rmSync(workDir, {recursive: true, force: true});
  }
}

async function main() {
  const postgres = container('docker.io/library/postgres:17-alpine', [
    '-e', 'POSTGRES_PASSWORD=nexus', '-e', 'POSTGRES_DB=nexus', '-p', '127.0.0.1::5432',
  ]);
  const redis = container('docker.io/library/redis:7-alpine', ['-p', '127.0.0.1::6379']);
  const mailpit = container('docker.io/axllent/mailpit:v1.31.3', ['-p', '127.0.0.1::1025', '-p', '127.0.0.1::8025']);
  const mailApi = `http://127.0.0.1:${port(mailpit, 8025)}/api/v1`;
  await waitFor('PostgreSQL', () => run('podman', ['exec', postgres, 'pg_isready', '-U', 'postgres']).includes('accepting'));
  await waitFor('Mailpit', async () => (await fetch(`${mailApi}/info`)).ok);

  const accountPort = 18000 + Math.floor(Math.random() * 1000);
  const accountUrl = `http://127.0.0.1:${accountPort}`;
  const account = spawn('node', ['dist/main.js'], {
    cwd: accountService,
    env: {
      ...process.env,
      PORT: String(accountPort),
      NODE_ENV: 'production',
      NEXUS_REGION: 'local',
      PUBLIC_URL: accountUrl,
      PORTAL_ORIGIN: accountUrl,
      DATABASE_URL: `postgres://postgres:nexus@127.0.0.1:${port(postgres, 5432)}/nexus`,
      REDIS_URL: `redis://127.0.0.1:${port(redis, 6379)}`,
      NEXUS_DATA_ENCRYPTION_KEYS: `local:${randomBytes(32).toString('base64')}`,
      SMTP_URL: `smtp://127.0.0.1:${port(mailpit, 1025)}`,
      MAIL_FROM: 'Nexus <no-reply@nexus.local>',
      WEBAUTHN_RP_ID: '127.0.0.1',
      WEBAUTHN_ORIGINS: accountUrl,
      CLOUD_INTERNAL_URL: 'http://127.0.0.1:9',
      PWNED_PASSWORDS_URL: 'disabled',
      LOG_LEVEL: 'warn',
    },
    stdio: ['ignore', 'inherit', 'inherit'],
  });
  processes.push(account);
  await waitFor('nexus-account', async () => (await fetch(`${accountUrl}/health/ready`)).ok);

  // Konto testowe z potwierdzonym adresem e-mail.
  const email = `f5-${suffix}@nexus.local`;
  const password = `Haslo-Testowe-${suffix}!`;
  const device = {name: 'Test F5', platform: 'linux'};
  const registered = await fetch(`${accountUrl}/v1/auth/register`, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({email, password, displayName: 'Test F5', locale: 'pl', device}),
  });
  if (!registered.ok) {
    throw new Error(`Rejestracja: HTTP ${registered.status} ${await registered.text()}`);
  }
  const verificationToken = await waitFor('e-mail weryfikacyjny', async () => {
    const search = await (await fetch(`${mailApi}/search?query=${encodeURIComponent(`to:"${email}"`)}&limit=1`)).json();
    const latest = search.messages?.[0];
    if (!latest) {
      return null;
    }
    const detail = await (await fetch(`${mailApi}/message/${latest.ID}`)).json();
    return /#token=([\w-]+)/.exec(detail.Text)?.[1] ?? null;
  });
  const verified = await fetch(`${accountUrl}/v1/auth/verify-email`, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({token: verificationToken}),
  });
  if (!verified.ok) {
    throw new Error(`Weryfikacja e-mail: HTTP ${verified.status}`);
  }

  // Dwie instancje przeglądarki: adresy tokenów i Sync wskazują lokalny Account (ADR-0026).
  const syncPassphrase = `fraza-${randomBytes(8).toString('hex')}`;
  async function launch(label) {
    const userDataDir = join(workDir, label);
    const context = await chromium.launchPersistentContext(userDataDir, {
      executablePath: chromeBinary,
      headless: true,
      // Playwright domyślnie wyłącza synchronizację i ruch w tle — test sprawdza właśnie synchronizację.
      ignoreDefaultArgs: ['--disable-sync', '--disable-background-networking'],
      args: [
        `--google-apis-url=${accountUrl}`,
        `--sync-url=${accountUrl}/v1/sync`,
        '--password-store=basic',
        '--no-first-run',
        '--disable-features=DiceWebSigninInterception',
        '--enable-logging',
        `--log-file=${join(workDir, `${label}.chrome.log`)}`,
        '--v=0',
        '--vmodule=sync_auth_manager=1,sync_service_impl=1,sync_engine_impl=1,http_bridge=1,oauth2_access_token_fetcher_impl=1,account_info_fetcher_gaia=1,gaia_oauth_client=1,nigori_sync_bridge_impl=1',
      ],
    });
    return context;
  }

  async function signIn(context, label) {
    const page = await context.newPage();
    await page.goto('chrome://nexus-signin');
    await page.locator('nexus-signin-app input[name=email]').fill(email);
    await page.locator('nexus-signin-app input[name=password]').fill(password);
    await page.locator('nexus-signin-app button[type=submit]').click();
    const passphrase = page.locator('nexus-signin-app input[name=passphrase]');
    const loginAlert = page.locator('nexus-signin-app [role=alert]');
    await passphrase.or(loginAlert).first().waitFor({timeout: 30_000});
    if (await loginAlert.count()) {
      throw new Error(`[${label}] logowanie odrzucone: ${await loginAlert.innerText()}`);
    }
    await passphrase.fill(syncPassphrase);
    await page.locator('nexus-signin-app button[type=submit]').click();
    const done = page.locator('nexus-signin-app h1', {hasText: 'Zalogowano'});
    const alert = page.locator('nexus-signin-app [role=alert]');
    await done.or(alert).first().waitFor({timeout: 30_000});
    if (await alert.count()) {
      throw new Error(`[${label}] strona logowania zgłosiła błąd: ${await alert.innerText()}`);
    }
    console.log(`[${label}] zalogowano na chrome://nexus-signin`);
    return page;
  }

  async function syncState(context) {
    const page = await context.newPage();
    await page.goto('chrome://sync-internals');
    await sleep(1000);
    const text = await page.locator('body').innerText();
    await page.close();
    return text;
  }

  const profileA = await launch('profile-a');
  const profileB = await launch('profile-b');
  try {
    await signIn(profileA, 'A');
    await signIn(profileB, 'B');

    const title = `Nexus F5 ${suffix}`;
    const url = `https://nexus-one.test/f5/${suffix}`;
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
    console.log('[B] zakładka zsynchronizowana: WYNIK POZYTYWNY');
  } catch (error) {
    for (const query of [
      'select count(*) as konta_sync from sync_accounts',
      'select count(*) as encje, count(distinct data_type) as typy from sync_entities',
      'select last_used_at from browser_credentials',
    ]) {
      try {
        console.error(run('podman', ['exec', postgres, 'psql', '-U', 'postgres', '-d', 'nexus', '-c', query]));
      } catch (queryError) {
        console.error(`zapytanie diagnostyczne: ${queryError}`);
      }
    }
    for (const [label, context] of [['A', profileA], ['B', profileB]]) {
      try {
        const state = await syncState(context);
        console.error(`--- chrome://sync-internals (${label}) ---\n${state.slice(0, 4000)}`);
      } catch {
        // Diagnostyka najlepszym wysiłkiem.
      }
    }
    throw error;
  } finally {
    await profileA.close();
    await profileB.close();
  }
}

try {
  await main();
  await cleanup();
} catch (error) {
  console.error(`WYNIK NEGATYWNY: ${error.stack ?? error}`);
  keepWorkDir = true;
  await cleanup();
  process.exit(1);
}
