// Nexus One — DAST (F10): OWASP ZAP na lokalnej instancji usługi Nexus uruchomionej jak w testach E2E
// (PostgreSQL, Redis, Mailpit w podmanie). ZAP importuje kontrakt OpenAPI usługi, skanuje pasywnie i aktywnie,
// a raport trafia do logs/security/zap-<usługa>.{html,json}. Kod wyjścia 1 przy alertach o ryzyku wysokim.
//
// Użycie: node scripts/dast/run-zap.mjs account
// Skanowane są wyłącznie usługi Nexus uruchomione przez ten skrypt na 127.0.0.1.

import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Harness} from '../../nexus-one-browser/test/e2e/harness.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const target = process.argv[2];
const SERVICES = {
  account: {
    dir: join(root, 'nexus-account', 'service'),
    openapi: join(root, 'nexus-account', 'packages', 'api-client', 'openapi.json'),
  },
  assistant: {
    dir: join(root, 'nexus-copilot', 'service'),
    openapi: join(root, 'nexus-copilot', 'packages', 'api-client', 'openapi.json'),
  },
};
if (!SERVICES[target]) {
  console.error(`Użycie: node scripts/dast/run-zap.mjs <${Object.keys(SERVICES).join('|')}>`);
  process.exit(2);
}
const reports = join(root, 'logs', 'security');
mkdirSync(reports, {recursive: true});

const plan = (url, openapi, token) => `env:
  contexts:
    - name: nexus-${target}
      urls: ["${url}"]
      includePaths: ["${url}.*"]
  parameters:
    failOnError: true
    progressToStdout: true
jobs:
  # Skan uwierzytelniony: każde żądanie ZAP niesie token konta testowego (trasy chronione, nie tylko 401).
  - type: replacer
    rules:
      - description: "Nexus access token"
        matchType: req_header
        matchString: Authorization
        replacementString: "Bearer ${token}"
  - type: openapi
    parameters:
      apiFile: "${openapi}"
      targetUrl: "${url}"
  - type: passiveScan-wait
    parameters:
      maxDuration: 5
  - type: activeScan
    parameters:
      context: nexus-${target}
      # Krócej niż czas życia tokenu dostępu (10 min), aby cały skan był uwierzytelniony.
      maxScanDurationInMins: 8
      threadPerHost: 4
  - type: report
    parameters:
      template: traditional-html
      reportDir: "${reports}"
      reportFile: zap-${target}.html
  - type: report
    parameters:
      template: traditional-json
      reportDir: "${reports}"
      reportFile: zap-${target}.json
`;

await new Harness(`dast-${target}`).run(async (harness) => {
  const accountUrl = await harness.startAccount(SERVICES.account.dir);
  // Asystent weryfikuje tokeny kluczami JWKS konta; dostawcy modeli nie są potrzebni do skanu API.
  const url = target === 'account' ? accountUrl : await harness.service('nexus-copilot', SERVICES.assistant.dir, () => ({
    DATABASE_URL: harness.database('nexus_assistant'),
    ACCOUNT_ISSUER: accountUrl,
    ACCOUNT_JWKS_URL: `${accountUrl}/.well-known/jwks.json`,
    ACCOUNT_INTERNAL_URL: accountUrl,
    PUBLIC_URL: 'http://127.0.0.1/assistant',
    NEXUS_DATA_ENCRYPTION_KEYS: `dast:${randomBytes(32).toString('base64')}`,
    ASSISTANT_DEFAULT_MODEL: 'ollama:llama4',
    OLLAMA_BASE_URL: 'http://127.0.0.1:9',
  }));
  await harness.createAccount();
  const login = await fetch(`${accountUrl}/v1/auth/login`, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({identifier: harness.email, password: harness.password, device: {name: 'ZAP', platform: 'linux'}}),
  });
  const token = (await login.json()).tokens.accessToken;
  const planFile = join(harness.workDir, 'zap-plan.yaml');
  writeFileSync(planFile, plan(url, SERVICES[target].openapi, token));
  const code = await new Promise((resolve) => {
    // Proxy ZAP na wolnym porcie (8080 bywa zajęty na hoście); w trybie -cmd proxy służy tylko skanerowi.
    const zapPort = String(21000 + Math.floor(Math.random() * 1000));
    const zap = spawn('zap', ['-cmd', '-port', zapPort, '-autorun', planFile], {stdio: 'inherit'});
    zap.on('exit', resolve);
  });
  if (code !== 0) {
    throw new Error(`ZAP zakończył się kodem ${code}`);
  }
  const report = JSON.parse(readFileSync(join(reports, `zap-${target}.json`), 'utf8'));
  const alerts = report.site.flatMap((site) => site.alerts);
  for (const alert of alerts) {
    console.log(`[${alert.riskdesc}] ${alert.name} (${alert.count})`);
  }
  const high = alerts.filter((alert) => alert.riskcode === '3');
  if (high.length > 0) {
    throw new Error(`Alerty o ryzyku wysokim: ${high.map((alert) => alert.name).join(', ')}`);
  }
  console.log(`DAST ${target}: brak alertów o ryzyku wysokim (alertów łącznie: ${alerts.length})`);
});
