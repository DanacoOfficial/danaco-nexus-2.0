// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/e2e/one/assistant-local.mjs
// Responsibility:   Implements assistant-local.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Nexus One — test trybu lokalnego asystenta (ADR-0030): profil bez konta Nexus włącza tryb lokalny, wybiera
// model z Ollamy na pętli zwrotnej i otrzymuje odpowiedź strumieniową NDJSON. Sprawdza, że historia rozmowy
// wraca do modelu w drugiej wiadomości i że żadna usługa Nexus nie jest potrzebna.
//
// Użycie: node assistant-local.mjs <binarka chrome>

import {createServer} from 'node:http';
import {Harness} from './harness.mjs';

const [chromeBinary] = process.argv.slice(2);
if (!chromeBinary) {
  console.error('Użycie: node assistant-local.mjs <chrome>');
  process.exit(2);
}

const MODEL = 'nexus-test:1b';
const ANSWERS = [['Lokalna ', 'odpowiedź.'], ['Druga ', 'odpowiedź.']];

// Serwer w formacie API Ollamy: /api/tags i /api/chat (NDJSON) — rejestruje żądania do asercji.
function startOllama() {
  const requests = [];
  const server = createServer(async (request, response) => {
    if (request.method === 'GET' && request.url === '/api/tags') {
      response.writeHead(200, {'content-type': 'application/json'});
      response.end(JSON.stringify({models: [{name: MODEL}, {name: 'inny:7b'}]}));
      return;
    }
    let body = '';
    for await (const chunk of request) {
      body += chunk;
    }
    requests.push(JSON.parse(body));
    const parts = ANSWERS[Math.min(requests.length - 1, ANSWERS.length - 1)];
    response.writeHead(200, {'content-type': 'application/x-ndjson'});
    for (const text of parts) {
      response.write(`${JSON.stringify({model: MODEL, message: {role: 'assistant', content: text}, done: false})}\n`);
    }
    response.end(`${JSON.stringify({model: MODEL, message: {role: 'assistant', content: ''}, done: true, done_reason: 'stop', prompt_eval_count: 9, eval_count: 4})}\n`);
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve({server, requests, url: `http://127.0.0.1:${server.address().port}`}));
  });
}

await new Harness('assistant-local').run(async (harness) => {
  const ollama = await startOllama();
  try {
    // Tryb lokalny nie korzysta z usług Nexus; adresy kont wskazują port bez nasłuchu.
    harness.accountUrl = 'http://127.0.0.1:9';
    const browser = await harness.launch(chromeBinary, 'profile', [`--nexus-ollama-url=${ollama.url}`]);
    const panel = await browser.newPage();
    await panel.goto('chrome://nexus-assistant.top-chrome/');
    await panel.locator('nexus-assistant-app input[name=local-mode]').check({timeout: 30_000});
    const model = panel.locator('nexus-assistant-app select[name=local-model]');
    await model.locator(`option[value="${MODEL}"]`).waitFor({state: 'attached', timeout: 30_000});
    await model.selectOption(MODEL);

    const send = async (text, expected) => {
      await panel.locator('nexus-assistant-app textarea[name=prompt]').fill(text);
      await panel.locator('nexus-assistant-app button[type=submit]').click();
      await panel.locator('nexus-assistant-app li.assistant', {hasText: expected}).waitFor({timeout: 30_000});
    };
    await send('Pierwsze pytanie', ANSWERS[0].join(''));
    await send('Drugie pytanie', ANSWERS[1].join(''));
    console.log('[panel] dwie odpowiedzi lokalnego modelu');

    const [first, second] = ollama.requests;
    if (first?.model !== MODEL || first.stream !== true) {
      throw new Error(`Nieoczekiwane pierwsze żądanie: ${JSON.stringify(first)}`);
    }
    const roles = second?.messages?.map((message) => `${message.role}:${message.content}`);
    const expectedRoles = [
      'user:Pierwsze pytanie',
      `assistant:${ANSWERS[0].join('')}`,
      'user:Drugie pytanie',
    ];
    if (JSON.stringify(roles) !== JSON.stringify(expectedRoles)) {
      throw new Error(`Historia rozmowy nie wróciła do modelu: ${JSON.stringify(roles)}`);
    }
    // Tryb i model zostają zapamiętane w profilu (dotyczą urządzenia).
    await panel.reload();
    await panel.locator('nexus-assistant-app select[name=local-model]').waitFor({timeout: 30_000});
    console.log('WYNIK POZYTYWNY: tryb lokalny rozmawia z Ollamą bez konta i usług Nexus');
  } finally {
    ollama.server.closeAllConnections();
    ollama.server.close();
  }
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
