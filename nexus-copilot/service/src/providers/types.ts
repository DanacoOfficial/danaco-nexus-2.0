import type { ProviderId } from '../config/config.js';

export interface ChatMessage {
  readonly role: 'system' | 'user' | 'assistant';
  readonly content: string;
}

export interface ChatRequest {
  readonly model: string;
  readonly messages: readonly ChatMessage[];
  readonly maxOutputTokens: number;
}

export type FinishReason = 'stop' | 'length' | 'content_filter' | 'error' | 'cancelled';

export type StreamEvent =
  | { readonly type: 'delta'; readonly text: string }
  | {
      readonly type: 'done';
      readonly inputTokens: number;
      readonly outputTokens: number;
      readonly finishReason: FinishReason;
    };

export interface ProviderEndpoint {
  readonly baseUrl: string;
  /** Klucz API; dostawca lokalny (Ollama) działa bez klucza. */
  readonly apiKey: string | undefined;
}

/**
 * Adapter dostawcy modeli: jeden format zdarzeń strumienia niezależnie od protokołu (SSE albo NDJSON).
 * Liczba tokenów pochodzi z ostatniego fragmentu odpowiedzi dostawcy — bez lokalnego tokenizera.
 */
export interface ModelProvider {
  readonly id: ProviderId;
  stream(
    endpoint: ProviderEndpoint,
    request: ChatRequest,
    signal: AbortSignal,
  ): AsyncIterable<StreamEvent>;
}

/** Błąd dostawcy; `retryable` oznacza awarię, po której gateway może przejść do modelu zapasowego. */
export class ProviderError extends Error {
  constructor(
    message: string,
    readonly status: number | undefined,
    readonly retryable: boolean,
  ) {
    super(message);
  }
}
