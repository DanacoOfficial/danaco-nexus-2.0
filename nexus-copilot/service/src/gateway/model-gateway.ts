import { Inject, Injectable } from '@nestjs/common';
import { APP_CONFIG, PROVIDER_IDS, type AppConfig, type ProviderId } from '../config/config.js';
import { DomainError } from '../common/problem.js';
import { ProviderKeysService } from '../keys/provider-keys.service.js';
import { UsageService } from '../usage/usage.service.js';
import {
  AnthropicProvider,
  GeminiProvider,
  OllamaProvider,
  OpenAiCompatibleProvider,
} from '../providers/adapters.js';
import {
  ProviderError,
  type ChatMessage,
  type ModelProvider,
  type ProviderEndpoint,
  type StreamEvent,
} from '../providers/types.js';

export interface ModelRef {
  readonly provider: ProviderId;
  readonly model: string;
}

export function parseModelRef(value: string): ModelRef {
  const separator = value.indexOf(':');
  return { provider: value.slice(0, separator) as ProviderId, model: value.slice(separator + 1) };
}

export const formatModelRef = (ref: ModelRef) => `${ref.provider}:${ref.model}`;

export type GatewayEvent =
  { readonly type: 'start'; readonly provider: ProviderId; readonly model: string } | StreamEvent;

export interface PreparedModel {
  readonly ref: ModelRef;
  readonly resolved: Resolved;
}

interface Resolved {
  readonly endpoint: ProviderEndpoint;
  /** Model serwerowy (klucz Nexus) liczy się do limitu planu; klucz użytkownika — nie. */
  readonly billedToPlan: boolean;
}

const providerUnavailable = (provider: string) =>
  new DomainError(
    'provider_unavailable',
    503,
    'Service Unavailable',
    `Dostawca ${provider} jest niedostępny`,
    {
      provider,
    },
  );

/** Maksymalna długość odpowiedzi modelu (tokeny) — ochrona limitów i kosztów pojedynczego żądania. */
export const MAX_OUTPUT_TOKENS = 4096;

/**
 * Brama modeli: wybór klucza (użytkownika albo serwerowego), limit planu dla modeli serwerowych i przejście do
 * modelu zapasowego, gdy dostawca zawiedzie, zanim wyśle pierwszy fragment odpowiedzi.
 */
@Injectable()
export class ModelGateway {
  private readonly providers: Record<ProviderId, ModelProvider>;
  private readonly baseUrls: Record<ProviderId, string | undefined>;
  private readonly serverKeys: Record<ProviderId, string | undefined>;

  constructor(
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly keys: ProviderKeysService,
    private readonly usage: UsageService,
  ) {
    const timeout = config.PROVIDER_TIMEOUT_MS;
    this.providers = {
      openai: new OpenAiCompatibleProvider('openai', timeout),
      openrouter: new OpenAiCompatibleProvider('openrouter', timeout, {
        'http-referer': config.PUBLIC_URL,
        'x-title': 'Nexus One',
      }),
      anthropic: new AnthropicProvider(timeout),
      gemini: new GeminiProvider(timeout),
      ollama: new OllamaProvider(timeout),
    };
    this.baseUrls = {
      openai: config.OPENAI_BASE_URL,
      openrouter: config.OPENROUTER_BASE_URL,
      anthropic: config.ANTHROPIC_BASE_URL,
      gemini: config.GEMINI_BASE_URL,
      ollama: config.OLLAMA_BASE_URL,
    };
    this.serverKeys = {
      openai: config.OPENAI_API_KEY,
      openrouter: config.OPENROUTER_API_KEY,
      anthropic: config.ANTHROPIC_API_KEY,
      gemini: config.GEMINI_API_KEY,
      ollama: undefined,
    };
  }

  /** Dostępność dostawców dla użytkownika (lista w interfejsie wyboru modelu). */
  async availability(userId: string) {
    const userKeys = new Set((await this.keys.list(userId)).map((key) => key.provider));
    return PROVIDER_IDS.map((id) => {
      const serverKey =
        id === 'ollama' ? this.baseUrls.ollama !== undefined : this.serverKeys[id] !== undefined;
      const userKey = userKeys.has(id);
      return { id, available: serverKey || userKey, serverKey, userKey, local: id === 'ollama' };
    });
  }

  private async resolve(userId: string, provider: ProviderId): Promise<Resolved> {
    const baseUrl = this.baseUrls[provider];
    if (baseUrl === undefined) throw providerUnavailable(provider);
    const userKey = provider === 'ollama' ? undefined : await this.keys.get(userId, provider);
    if (userKey !== undefined)
      return { endpoint: { baseUrl, apiKey: userKey }, billedToPlan: false };
    const serverKey = this.serverKeys[provider];
    if (serverKey === undefined && provider !== 'ollama') throw providerUnavailable(provider);
    return { endpoint: { baseUrl, apiKey: serverKey }, billedToPlan: true };
  }

  /** Kontrola przed zapisem wiadomości: model wybrany przez użytkownika jest dostępny i mieści się w limicie. */
  async preflight(
    principal: { userId: string; plan: string },
    ref: ModelRef,
  ): Promise<PreparedModel> {
    const resolved = await this.resolve(principal.userId, ref.provider);
    if (resolved.billedToPlan) await this.usage.assertWithinLimit(principal.userId, principal.plan);
    return { ref, resolved };
  }

  /**
   * Strumień odpowiedzi modelu przygotowanego w `preflight`. Modele zapasowe niedostępne dla użytkownika
   * (brak klucza, limit) są pomijane; błąd końcowy to ostatni błąd dostawcy.
   */
  async *stream(
    principal: { userId: string; plan: string },
    primary: PreparedModel,
    messages: readonly ChatMessage[],
    signal: AbortSignal,
  ): AsyncGenerator<GatewayEvent> {
    // Treść rozmowy trafia do innego dostawcy tylko w ramach modeli serwerowych Nexus: wybór dostawcy z własnym
    // kluczem użytkownika jest wiążący, a model zapasowy z kluczem użytkownika nie jest używany.
    const fallbacks = primary.resolved.billedToPlan
      ? this.config.ASSISTANT_FALLBACK_MODELS.map(parseModelRef).filter(
          (candidate, index, all) =>
            formatModelRef(candidate) !== formatModelRef(primary.ref) &&
            all.findIndex((other) => formatModelRef(other) === formatModelRef(candidate)) === index,
        )
      : [];
    let lastError: ProviderError | undefined;
    for (const candidate of [primary.ref, ...fallbacks]) {
      let resolved = primary.resolved;
      if (candidate !== primary.ref) {
        try {
          ({ resolved } = await this.preflight(principal, candidate));
        } catch {
          continue;
        }
        if (!resolved.billedToPlan) continue;
      }
      let started = false;
      try {
        for await (const event of this.providers[candidate.provider].stream(
          resolved.endpoint,
          { model: candidate.model, messages, maxOutputTokens: MAX_OUTPUT_TOKENS },
          signal,
        )) {
          if (!started) {
            started = true;
            yield { type: 'start', provider: candidate.provider, model: candidate.model };
          }
          if (event.type === 'done' && resolved.billedToPlan) {
            await this.usage.record(principal.userId, event.inputTokens, event.outputTokens);
          }
          yield event;
        }
        return;
      } catch (error) {
        if (started || !(error instanceof ProviderError) || !error.retryable) throw error;
        lastError = error;
      }
    }
    throw lastError as ProviderError;
  }
}
