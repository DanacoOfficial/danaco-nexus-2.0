import type { ProviderId } from '../config/config.js';
import { parseJson, sseEvents, streamLines } from './transport.js';
import {
  ProviderError,
  type ChatRequest,
  type FinishReason,
  type ModelProvider,
  type ProviderEndpoint,
  type StreamEvent,
} from './types.js';

const systemText = (request: ChatRequest) =>
  request.messages
    .filter((message) => message.role === 'system')
    .map((message) => message.content)
    .join('\n\n');
const dialogue = (request: ChatRequest) =>
  request.messages.filter((message) => message.role !== 'system');
/** Liczniki tokenów pomijane przez dostawcę, gdy wynoszą zero. */
const count = (value: number | undefined) => value ?? 0;
const providerFailure = (error: unknown) =>
  new ProviderError(`Błąd dostawcy: ${JSON.stringify(error)}`, undefined, true);

/** OpenAI Chat Completions (SSE) — ten sam format obsługuje OpenRouter. */
interface OpenAiChunk {
  choices?: { delta?: { content?: string | null }; finish_reason?: string | null }[];
  usage?: { prompt_tokens: number; completion_tokens: number } | null;
  error?: unknown;
}

const OPENAI_FINISH: Record<string, FinishReason> = {
  stop: 'stop',
  length: 'length',
  content_filter: 'content_filter',
};

export class OpenAiCompatibleProvider implements ModelProvider {
  constructor(
    readonly id: Extract<ProviderId, 'openai' | 'openrouter'>,
    private readonly idleTimeoutMs: number,
    private readonly extraHeaders: Record<string, string> = {},
  ) {}

  async *stream(
    endpoint: ProviderEndpoint,
    request: ChatRequest,
    signal: AbortSignal,
  ): AsyncGenerator<StreamEvent> {
    const lines = streamLines(
      `${endpoint.baseUrl}/chat/completions`,
      {
        headers: { authorization: `Bearer ${String(endpoint.apiKey)}`, ...this.extraHeaders },
        body: {
          model: request.model,
          messages: request.messages,
          stream: true,
          stream_options: { include_usage: true },
          max_completion_tokens: request.maxOutputTokens,
        },
      },
      signal,
      this.idleTimeoutMs,
    );
    let finishReason: FinishReason = 'stop';
    for await (const { data } of sseEvents(lines)) {
      if (data === '[DONE]') break;
      const chunk = parseJson<OpenAiChunk>(data);
      if (chunk.error !== undefined) throw providerFailure(chunk.error);
      const choice = chunk.choices?.[0];
      const text = choice?.delta?.content;
      if (typeof text === 'string' && text !== '') yield { type: 'delta', text };
      if (choice?.finish_reason) finishReason = OPENAI_FINISH[choice.finish_reason] ?? 'stop';
      if (chunk.usage) {
        yield {
          type: 'done',
          inputTokens: chunk.usage.prompt_tokens,
          outputTokens: chunk.usage.completion_tokens,
          finishReason,
        };
        return;
      }
    }
    throw new ProviderError('Strumień zakończony bez podsumowania zużycia', undefined, true);
  }
}

/** Anthropic Messages API (SSE). */
type AnthropicEvent =
  | { type: 'message_start'; message: { usage: { input_tokens: number } } }
  | { type: 'content_block_delta'; delta: { type: string; text: string } }
  | { type: 'message_delta'; delta: { stop_reason: string }; usage: { output_tokens: number } }
  | { type: 'message_stop' }
  | { type: 'error'; error: unknown }
  | { type: 'ping' | 'content_block_start' | 'content_block_stop' };

const ANTHROPIC_FINISH: Record<string, FinishReason> = {
  end_turn: 'stop',
  stop_sequence: 'stop',
  max_tokens: 'length',
  refusal: 'content_filter',
};

export class AnthropicProvider implements ModelProvider {
  readonly id = 'anthropic' as const;

  constructor(private readonly idleTimeoutMs: number) {}

  async *stream(
    endpoint: ProviderEndpoint,
    request: ChatRequest,
    signal: AbortSignal,
  ): AsyncGenerator<StreamEvent> {
    const system = systemText(request);
    const lines = streamLines(
      `${endpoint.baseUrl}/v1/messages`,
      {
        headers: { 'x-api-key': String(endpoint.apiKey), 'anthropic-version': '2023-06-01' },
        body: {
          model: request.model,
          max_tokens: request.maxOutputTokens,
          ...(system === '' ? {} : { system }),
          messages: dialogue(request),
          stream: true,
        },
      },
      signal,
      this.idleTimeoutMs,
    );
    let inputTokens = 0;
    let outputTokens = 0;
    let finishReason: FinishReason = 'stop';
    for await (const { data } of sseEvents(lines)) {
      const event = parseJson<AnthropicEvent>(data);
      if (event.type === 'message_start') {
        inputTokens = event.message.usage.input_tokens;
      } else if (event.type === 'content_block_delta' && event.delta.type === 'text_delta') {
        yield { type: 'delta', text: event.delta.text };
      } else if (event.type === 'message_delta') {
        outputTokens = event.usage.output_tokens;
        finishReason = ANTHROPIC_FINISH[event.delta.stop_reason] ?? 'stop';
      } else if (event.type === 'message_stop') {
        yield { type: 'done', inputTokens, outputTokens, finishReason };
        return;
      } else if (event.type === 'error') {
        throw providerFailure(event.error);
      }
    }
    throw new ProviderError('Strumień zakończony bez zdarzenia message_stop', undefined, true);
  }
}

/** Google Gemini `streamGenerateContent` (SSE). */
interface GeminiChunk {
  candidates?: { content?: { parts?: { text?: string }[] }; finishReason?: string }[];
  usageMetadata?: { promptTokenCount?: number; candidatesTokenCount?: number };
  error?: unknown;
}

export class GeminiProvider implements ModelProvider {
  readonly id = 'gemini' as const;

  constructor(private readonly idleTimeoutMs: number) {}

  async *stream(
    endpoint: ProviderEndpoint,
    request: ChatRequest,
    signal: AbortSignal,
  ): AsyncGenerator<StreamEvent> {
    const system = systemText(request);
    const lines = streamLines(
      `${endpoint.baseUrl}/v1beta/models/${encodeURIComponent(request.model)}:streamGenerateContent?alt=sse`,
      {
        headers: { 'x-goog-api-key': String(endpoint.apiKey) },
        body: {
          contents: dialogue(request).map((message) => ({
            role: message.role === 'assistant' ? 'model' : 'user',
            parts: [{ text: message.content }],
          })),
          ...(system === '' ? {} : { systemInstruction: { parts: [{ text: system }] } }),
          generationConfig: { maxOutputTokens: request.maxOutputTokens },
        },
      },
      signal,
      this.idleTimeoutMs,
    );
    let usage = { inputTokens: 0, outputTokens: 0 };
    let finishReason: FinishReason | undefined;
    for await (const { data } of sseEvents(lines)) {
      const chunk = parseJson<GeminiChunk>(data);
      if (chunk.error !== undefined) throw providerFailure(chunk.error);
      const candidate = chunk.candidates?.[0];
      const text = (candidate?.content?.parts ?? []).map((part) => part.text ?? '').join('');
      if (text !== '') yield { type: 'delta', text };
      if (chunk.usageMetadata !== undefined) {
        usage = {
          inputTokens: count(chunk.usageMetadata.promptTokenCount),
          outputTokens: count(chunk.usageMetadata.candidatesTokenCount),
        };
      }
      if (candidate?.finishReason !== undefined) {
        finishReason =
          candidate.finishReason === 'STOP'
            ? 'stop'
            : candidate.finishReason === 'MAX_TOKENS'
              ? 'length'
              : 'content_filter';
      }
    }
    if (finishReason === undefined) {
      throw new ProviderError('Strumień zakończony bez finishReason', undefined, true);
    }
    yield { type: 'done', ...usage, finishReason };
  }
}

/** Ollama `/api/chat` (NDJSON — jeden obiekt JSON w wierszu). */
interface OllamaLine {
  message: { content: string };
  done?: boolean;
  done_reason?: string;
  prompt_eval_count?: number;
  eval_count?: number;
  error?: string;
}

export class OllamaProvider implements ModelProvider {
  readonly id = 'ollama' as const;

  constructor(private readonly idleTimeoutMs: number) {}

  async *stream(
    endpoint: ProviderEndpoint,
    request: ChatRequest,
    signal: AbortSignal,
  ): AsyncGenerator<StreamEvent> {
    const lines = streamLines(
      `${endpoint.baseUrl}/api/chat`,
      {
        headers: {},
        body: {
          model: request.model,
          messages: request.messages,
          stream: true,
          options: { num_predict: request.maxOutputTokens },
        },
      },
      signal,
      this.idleTimeoutMs,
    );
    for await (const line of lines) {
      if (line.trim() === '') continue;
      const chunk = parseJson<OllamaLine>(line);
      if (chunk.error !== undefined) throw new ProviderError(chunk.error, undefined, true);
      if (chunk.message.content !== '') yield { type: 'delta', text: chunk.message.content };
      if (chunk.done === true) {
        yield {
          type: 'done',
          inputTokens: count(chunk.prompt_eval_count),
          outputTokens: count(chunk.eval_count),
          finishReason: chunk.done_reason === 'length' ? 'length' : 'stop',
        };
        return;
      }
    }
    throw new ProviderError('Strumień zakończony bez znacznika done', undefined, true);
  }
}
