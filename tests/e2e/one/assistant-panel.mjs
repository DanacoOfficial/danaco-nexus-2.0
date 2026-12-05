// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/assistant-panel.mjs
// Responsibility:   Implements assistant-panel.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test panelu asystenta: zalogowany profil otwiera chrome://nexus-assistant.top-chrome, wysyła
// wiadomość i otrzymuje odpowiedź strumieniową z usługi nexus-copilot (dostawca w formacie OpenAI na serwerze
// testowym). Sprawdza cały łańcuch: token konta z zakresem `assistant`, API asystenta, SSE i Mojo (ADR-0028).
//
// Użycie: node assistant-panel.mjs <chrome> <services/one-sync-server> <nexus-copilot/service>

import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {Harness} from './harness.mjs';

const [chromeBinary, accountService, assistantService] = process.argv.slice(2);
if (!chromeBinary || !accountService || !assistantService) {
  console.error('Użycie: node assistant-panel.mjs <chrome> <services/one-sync-server> <nexus-copilot/service>');
  process.exit(2);
}

const ANSWER = ['Cześć ', 'z modelu ', 'testowego.'];

// Serwer dostawcy w formacie OpenAI Chat Completions (SSE) — rejestruje żądania do asercji.
function startProvider() {
  const requests = [];
  const server = createServer(async (request, response) => {
    let body = '';
    for await (const chunk of request) {
      body += chunk;
    }
    requests.push({path: request.url, authorization: request.headers.authorization, body: JSON.parse(body)});
    response.writeHead(200, {'content-type': 'text/event-stream'});
    for (const text of ANSWER) {
      response.write(`data: ${JSON.stringify({choices: [{delta: {content: text}, finish_reason: null}]})}\n\n`);
    }
    response.write(`data: ${JSON.stringify({choices: [{delta: {}, finish_reason: 'stop'}]})}\n\n`);
    response.write(`data: ${JSON.stringify({choices: [], usage: {prompt_tokens: 12, completion_tokens: 6}})}\n\n`);
    response.end('data: [DONE]\n\n');
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve({server, requests, url: `http://127.0.0.1:${server.address().port}/v1`}));
  });
}

await new Harness('assistant').run(async (harness) => {
  const provider = await startProvider();
  try {
    const accountUrl = await harness.startAccount(accountService);
    await harness.createAccount();
    const assistantUrl = await harness.service('nexus-copilot', assistantService, () => ({
      DATABASE_URL: harness.database('nexus_assistant'),
      ACCOUNT_ISSUER: accountUrl,
      ACCOUNT_JWKS_URL: `${accountUrl}/.well-known/jwks.json`,
      ACCOUNT_INTERNAL_URL: accountUrl,
      PUBLIC_URL: 'http://127.0.0.1/assistant',
      DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: `e2e:${randomBytes(32).toString('base64')}`,
      OPENAI_API_KEY: 'sk-e2e',
      OPENAI_BASE_URL: provider.url,
      ASSISTANT_DEFAULT_MODEL: 'openai:test-model',
    }));

    const browser = await harness.launch(chromeBinary, 'profile', [`--nexus-assistant-url=${assistantUrl}`]);
    await harness.signIn(browser, 'profil', `fraza-${randomBytes(8).toString('hex')}`);

    const panel = await browser.newPage();
    await panel.goto('chrome://nexus-assistant.top-chrome/');
    const prompt = panel.locator('nexus-assistant-app textarea[name=prompt]');
    await prompt.waitFor({timeout: 30_000});
    await prompt.fill('Przywitaj się.');
    await panel.locator('nexus-assistant-app button[type=submit]').click();

    const answer = panel.locator('nexus-assistant-app li.assistant');
    await answer.filter({hasText: ANSWER.join('')}).first().waitFor({timeout: 30_000});
    console.log(`[panel] odpowiedź asystenta: „${await answer.last().innerText()}”`);

    const call = provider.requests.at(-1);
    if (call?.authorization !== 'Bearer sk-e2e' || call.body.model !== 'test-model' ||
        !JSON.stringify(call.body.messages).includes('Przywitaj się.')) {
      throw new Error(`Nieoczekiwane żądanie do dostawcy: ${JSON.stringify(call)}`);
    }
    // Rozmowa jest zapisana na koncie: po ponownym otwarciu panelu widnieje na liście.
    await panel.reload();
    await panel.locator('nexus-assistant-app select option', {hasText: 'Przywitaj się.'}).waitFor({state: 'attached', timeout: 30_000});
    console.log('[panel] rozmowa zapisana na koncie: WYNIK POZYTYWNY');
  } finally {
    provider.server.closeAllConnections();
    provider.server.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
