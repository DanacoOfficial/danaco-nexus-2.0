// Nexus One — NF-7: uruchamia Nexus Account jak w testach E2E (PostgreSQL, Redis, Mailpit w podmanie), zakłada
// konto testowe i wykonuje scenariusz k6 (scripts/load/account.k6.js). Wynik k6 trafia do
// logs/load/account-summary.json; kod wyjścia 1, gdy progi p95 < 200 ms albo błędy < 1% nie są spełnione.
//
// Użycie: node scripts/load/run-account-load.mjs [żądania/s, domyślnie 1000] [czas, domyślnie 60s]

import {spawn} from 'node:child_process';
import {mkdirSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Harness} from '../../nexus-one-browser/test/e2e/harness.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const [rate = '1000', duration = '60s'] = process.argv.slice(2);
const reports = join(root, 'logs', 'load');
mkdirSync(reports, {recursive: true});

await new Harness('load').run(async (harness) => {
  const url = await harness.startAccount(join(root, 'nexus-account', 'service'));
  await harness.createAccount();
  const code = await new Promise((resolve) => {
    const k6 = spawn('k6', [
      'run', '--quiet',
      '--summary-export', join(reports, 'account-summary.json'),
      join(root, 'scripts', 'load', 'account.k6.js'),
    ], {
      stdio: 'inherit',
      env: {...process.env, ACCOUNT_URL: url, EMAIL: harness.email, PASSWORD: harness.password, RATE: rate, DURATION: duration},
    });
    k6.on('exit', resolve);
  });
  if (code !== 0) {
    throw new Error(`k6: progi NF-7 niespełnione (kod ${code})`);
  }
  console.log('NF-7: progi p95 < 200 ms i błędy < 1% spełnione');
});
