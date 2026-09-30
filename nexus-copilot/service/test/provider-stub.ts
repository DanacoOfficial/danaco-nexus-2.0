import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import type { AddressInfo } from 'node:net';

export interface RecordedRequest {
  path: string;
  headers: IncomingMessage['headers'];
  body: Record<string, unknown>;
}

/** Scenariusz odpowiedzi: fragmenty tekstu, status HTTP, błąd w trakcie strumienia albo zawieszenie. */
export interface Scenario {
  chunks?: string[];
  status?: number;
  failAfter?: number;
  hang?: boolean;
  /** Opóźnienie między fragmentami (ms) — testy przerwania przez klienta. */
  delayMs?: number;
  finish?: string;
  garbage?: boolean;
  truncate?: boolean;
}

const sse = (event: string | undefined, data: unknown) =>
  `${event === undefined ? '' : `event: ${event}\n`}data: ${typeof data === 'string' ? data : JSON.stringify(data)}\n\n`;

type Wire = (scenario: Required<Pick<Scenario, 'chunks'>> & Scenario) => {
  contentType: string;
  frames: string[];
  error: string;
  end: string[];
};

/** Formaty przewodowe dostawców — dokładnie to, co wysyłają ich API strumieniowe. */
const WIRES: Record<string, Wire> = {
  openai: (scenario) => ({
    contentType: 'text/event-stream',
    frames: [
      ': keep-alive\n\n',
      ...scenario.chunks.map((text) =>
        sse(undefined, { choices: [{ delta: { content: text }, finish_reason: null }] }),
      ),
    ],
    error: sse(undefined, { error: { message: 'przeciążenie' } }),
    end: [
      sse(undefined, { choices: [{ delta: {}, finish_reason: scenario.finish ?? 'stop' }] }),
      sse(undefined, { choices: [], usage: { prompt_tokens: 11, completion_tokens: 7 } }),
      sse(undefined, '[DONE]'),
    ],
  }),
  anthropic: (scenario) => ({
    contentType: 'text/event-stream',
    frames: [
      sse('message_start', { type: 'message_start', message: { usage: { input_tokens: 13 } } }),
      sse('ping', { type: 'ping' }),
      'event: ping\n\n',
      ...scenario.chunks.map((text) =>
        sse('content_block_delta', {
          type: 'content_block_delta',
          delta: { type: 'text_delta', text },
        }),
      ),
    ],
    error: sse('error', { type: 'error', error: { message: 'overloaded_error' } }),
    end: [
      sse('message_delta', {
        type: 'message_delta',
        delta: { stop_reason: scenario.finish ?? 'end_turn' },
        usage: { output_tokens: 9 },
      }),
      sse('message_stop', { type: 'message_stop' }),
    ],
  }),
  gemini: (scenario) => ({
    contentType: 'text/event-stream',
    frames: scenario.chunks.map((text) =>
      sse(undefined, { candidates: [{ content: { parts: [{ text }, {}] } }] }),
    ),
    error: sse(undefined, { error: { message: 'RESOURCE_EXHAUSTED' } }),
    end: [
      `data: ${JSON.stringify({
        candidates: [{ finishReason: scenario.finish ?? 'STOP' }],
        usageMetadata:
          scenario.finish === 'SAFETY'
            ? { promptTokenCount: 17 }
            : { promptTokenCount: 17, candidatesTokenCount: 5 },
      })}`,
    ],
  }),
  ollama: (scenario) => ({
    contentType: 'application/x-ndjson',
    frames: scenario.chunks.map(
      (text) => `${JSON.stringify({ message: { content: text }, done: false })}\n\n`,
    ),
    error: `${JSON.stringify({ error: 'model not found' })}\n`,
    end: [
      `${JSON.stringify({
        message: { content: '' },
        done: true,
        done_reason: scenario.finish ?? 'stop',
        ...(scenario.finish === 'cached' ? {} : { prompt_eval_count: 19, eval_count: 3 }),
      })}\n`,
    ],
  }),
};

/** Serwer HTTP udający jednego dostawcę modeli; zapisuje żądania do asercji. */
export class ProviderStub {
  private server: Server | undefined;
  readonly requests: RecordedRequest[] = [];
  scenario: Scenario = {};
  baseUrl = '';
  aborted = 0;

  constructor(private readonly wire: keyof typeof WIRES) {}

  async start(prefix = ''): Promise<void> {
    this.server = createServer((request, response) => void this.handle(request, response));
    await new Promise<void>((resolve) => this.server?.listen(0, '127.0.0.1', resolve));
    this.baseUrl = `http://127.0.0.1:${(this.server.address() as AddressInfo).port}${prefix}`;
  }

  private async handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
    let raw = '';
    for await (const chunk of request) raw += String(chunk);
    this.requests.push({
      path: request.url ?? '',
      headers: request.headers,
      body: JSON.parse(raw) as Record<string, unknown>,
    });
    const scenario = { chunks: ['Dzień ', 'dobry'], ...this.scenario };
    if (scenario.status !== undefined) {
      response.writeHead(scenario.status, { 'content-type': 'application/json' });
      response.end(JSON.stringify({ error: { message: `status ${scenario.status}` } }));
      return;
    }
    const wire = WIRES[this.wire]?.(scenario);
    if (wire === undefined) return;
    response.writeHead(200, { 'content-type': wire.contentType });
    response.on('close', () => {
      if (!response.writableFinished) this.aborted += 1;
    });
    if (scenario.hang === true) return;
    if (scenario.garbage === true) {
      response.end(this.wire === 'ollama' ? '{nie-json\n' : 'data: {nie-json\n\n');
      return;
    }
    for (const [index, frame] of wire.frames.entries()) {
      if (response.destroyed) return;
      if (scenario.failAfter === index) {
        response.end(wire.error);
        return;
      }
      response.write(frame);
      if (scenario.delayMs !== undefined)
        await new Promise((resolve) => setTimeout(resolve, scenario.delayMs));
    }
    if (scenario.truncate === true) {
      response.end();
      return;
    }
    response.end(wire.end.join(''));
  }

  async stop(): Promise<void> {
    this.server?.closeAllConnections();
    await new Promise<void>((resolve) => this.server?.close(() => resolve()));
  }
}
