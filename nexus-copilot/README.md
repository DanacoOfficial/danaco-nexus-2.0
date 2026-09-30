# Nexus Assistant (`nexus-copilot`)

Usługa asystenta AI ekosystemu Nexus One. Identyfikator techniczny to `assistant` (ADR-0009), a nazwa
repozytorium pochodzi ze zlecenia. Usługa działa jako brama modeli pięciu dostawców i obsługuje:

- rozmowy ze streamingiem SSE;
- klucze API użytkowników;
- miesięczne limity planów;
- wyodrębnianie tekstu z dokumentów.

## Architektura (ADR-0025)

- NestJS 12 na Fastify; baza PostgreSQL przez Drizzle (`conversations`, `messages`, `provider_keys`,
  `usage_daily`).
- Adaptery na `fetch`, bez SDK dostawców:
  - OpenAI i OpenRouter (Chat Completions SSE);
  - Anthropic (Messages SSE);
  - Gemini (`streamGenerateContent` SSE);
  - Ollama (NDJSON).

  Tokeny liczy dostawca, w ostatnim fragmencie odpowiedzi.

- Wybór klucza: klucz użytkownika (szyfrowany AES-256-GCM), potem klucz serwerowy. Model zapasowy włącza się
  przy awarii przed pierwszym fragmentem odpowiedzi.
- Limit miesięczny tokenów modeli serwerowych pochodzi z planu Nexus Account (`assistantMonthlyTokens`).
- Treść strony i dokumentu trafia do modelu tylko na jawne żądanie, jako materiał źródłowy ujęty w `<source>`.

## API (skrót)

| Trasa                                                               | Opis                                                                   |
| ------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `POST/GET /v1/assistant/conversations`                              | nowa rozmowa (`model` w notacji `dostawca:model`); lista z kursorem    |
| `GET/PATCH/DELETE /v1/assistant/conversations/:id`                  | rozmowa z wiadomościami, zmiana tytułu, modelu i instrukcji, usunięcie |
| `POST /v1/assistant/conversations/:id/messages`                     | wiadomość i odpowiedź SSE: `start`, `delta`, `done`, `error`           |
| `GET /v1/assistant/providers`                                       | dostępność dostawców: klucz serwerowy, klucz użytkownika, tryb lokalny |
| `GET /v1/assistant/keys`, `PUT/DELETE /v1/assistant/keys/:provider` | klucze użytkownika (zwracana tylko podpowiedź)                         |
| `GET /v1/assistant/usage`                                           | zużycie miesiąca wobec limitu planu                                    |
| `POST /v1/assistant/documents`                                      | tekst z PDF, DOCX, TXT, Markdown, HTML (surowe bajty z `Content-Type`) |

Wiadomość może zawierać `task` (`chat`, `summarize`, `translate` z `targetLanguage`) i `context` (`page` albo
`document`: tytuł, adres, tekst).

## Praca lokalna

```bash
pnpm install
pnpm build && pnpm lint && pnpm typecheck
pnpm test          # Testcontainers PostgreSQL + atrapy HTTP pięciu dostawców w ich formatach przewodowych
node service/dist/openapi.js packages/api-client/openapi.json
```

## Konfiguracja

| Grupa             | Zmienne                                                                                                                                          |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Usługa            | `NEXUS_REGION`, `PUBLIC_URL`, `LOG_LEVEL`, `OTEL_EXPORTER_OTLP_ENDPOINT`                                                                         |
| Baza, szyfrowanie | `DATABASE_URL`, `NEXUS_DATA_ENCRYPTION_KEYS` (`kid:base64`, pierwszy szyfruje)                                                                   |
| Nexus Account     | `ACCOUNT_ISSUER`, `ACCOUNT_JWKS_URL`, `ACCOUNT_INTERNAL_URL`                                                                                     |
| Dostawcy          | `OPENAI_API_KEY`/`_BASE_URL`, `ANTHROPIC_API_KEY`/`_BASE_URL`, `GEMINI_API_KEY`/`_BASE_URL`, `OPENROUTER_API_KEY`/`_BASE_URL`, `OLLAMA_BASE_URL` |
| Modele            | `ASSISTANT_DEFAULT_MODEL`, `ASSISTANT_FALLBACK_MODELS`, `PROVIDER_TIMEOUT_MS`                                                                    |
| Dokumenty         | `DOCUMENT_MAX_BYTES`, `DOCUMENT_MAX_CHARS`                                                                                                       |

Zadanie konserwacyjne `node dist/maintenance.js` (CronJob, raz na dobę) trwale usuwa rozmowy, które użytkownik
usunął ponad 30 dni wcześniej.
