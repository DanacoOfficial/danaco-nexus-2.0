import { ProviderError } from './types.js';

/** Statusy, po których warto spróbować modelu zapasowego: limity, przeciążenie, awarie serwera. */
const RETRYABLE = new Set([408, 425, 429, 500, 502, 503, 504, 529]);

/**
 * Żądanie strumieniowe do dostawcy. Limit czasu dotyczy oczekiwania na odpowiedź i każdej przerwy między
 * fragmentami (nie całej odpowiedzi — długie odpowiedzi są poprawne, zawieszone połączenia nie).
 */
export async function* streamLines(
  url: string,
  init: { headers: Record<string, string>; body: unknown },
  signal: AbortSignal,
  idleTimeoutMs: number,
): AsyncGenerator<string> {
  const idle = new AbortController();
  let timer = setTimeout(() => idle.abort(), idleTimeoutMs);
  const combined = AbortSignal.any([signal, idle.signal]);
  try {
    let response: Response;
    try {
      response = await fetch(url, {
        method: 'POST',
        headers: { 'content-type': 'application/json', ...init.headers },
        body: JSON.stringify(init.body),
        signal: combined,
      });
    } catch (error) {
      throw toProviderError(error, signal);
    }
    if (!response.ok || response.body === null) {
      const text = await response.text().catch(() => '');
      throw new ProviderError(
        `HTTP ${response.status}: ${text.slice(0, 500)}`,
        response.status,
        RETRYABLE.has(response.status),
      );
    }
    const decoder = new TextDecoder();
    let buffer = '';
    const reader = response.body.getReader();
    for (;;) {
      let chunk: ReadableStreamReadResult<Uint8Array>;
      try {
        chunk = await reader.read();
      } catch (error) {
        throw toProviderError(error, signal);
      }
      clearTimeout(timer);
      timer = setTimeout(() => idle.abort(), idleTimeoutMs);
      if (chunk.done) break;
      buffer += decoder.decode(chunk.value, { stream: true });
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop() as string;
      yield* lines;
    }
    if (buffer !== '') yield buffer;
  } finally {
    clearTimeout(timer);
  }
}

function toProviderError(error: unknown, clientSignal: AbortSignal): Error {
  // Przerwanie przez klienta nie jest awarią dostawcy — przekazywane dalej bez zmian.
  if (clientSignal.aborted) return clientSignal.reason as Error;
  return new ProviderError(`Połączenie z dostawcą: ${String(error)}`, undefined, true);
}

/** Zdarzenia Server-Sent Events: pola `event` i `data` (wieloliniowe `data` łączone znakiem nowej linii). */
export async function* sseEvents(
  lines: AsyncIterable<string>,
): AsyncGenerator<{ event: string; data: string }> {
  let event = 'message';
  let data: string[] = [];
  for await (const line of lines) {
    if (line === '') {
      if (data.length > 0) yield { event, data: data.join('\n') };
      event = 'message';
      data = [];
    } else if (line.startsWith('event:')) {
      event = line.slice(6).trim();
    } else if (line.startsWith('data:')) {
      data.push(line.slice(5).replace(/^ /, ''));
    }
  }
  if (data.length > 0) yield { event, data: data.join('\n') };
}

export function parseJson<T>(data: string): T {
  try {
    return JSON.parse(data) as T;
  } catch {
    throw new ProviderError('Nieprawidłowy fragment odpowiedzi dostawcy', undefined, false);
  }
}
