<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/agent-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-api

## Cel
Proces HTTP modułu Agent Nexus (FastAPI, Python 3.12, pakiet `agent-api-process`, polecenie `nexus-agent-api`). Nasłuchuje wyłącznie na `127.0.0.1`: API domyślnie na porcie 9370, metryki Prometheus (`GET /metrics`) na osobnym porcie, domyślnie 9371. Obsługuje `/health/*` oraz trasy pakietu `nexus_agent_api` zamontowane pod `/api/agent/v1` (lista `routing.ROUTERS`).

Trasy wymagają tokenu `nexus-identity` (ES256, JWKS wystawcy) z odbiorcą `nexus-agent` i zakresem `nexus.agent` albo `nexus.assistant`. Kontem wywołującego jest `sub` tokenu (UUID). Token z wymiany RFC 8693 z roszczeniem `act` zapisuje przy rozmowie identyfikator klienta działającego w imieniu konta.

| Metoda | Trasa | Opis |
|---|---|---|
| GET | `/api/agent/v1/commands` | polecenia „/” dla menu pola wiadomości; `mode=chat` zawęża listę do trybu rozmowy |
| GET, POST | `/api/agent/v1/conversations` | lista rozmów konta; utworzenie rozmowy (201) |
| GET, PATCH, DELETE | `/api/agent/v1/conversations/{id}` | szczegóły z wiadomościami; zmiana tytułu; usunięcie |
| GET | `/api/agent/v1/conversations/{id}/messages` | historia wypowiedzi (`user`, `assistant`; bez wyników narzędzi) stronami od najnowszej: `before_id`, `limit` 1–200 (domyślnie 50); odpowiedź `{items: [{id, role, run_id, text, file_refs, created_at, tools}], next_before_id}` w kolejności chronologicznej; `tools` (`tool_use_id`, `name`, `status`, `summary`, `duration_ms`) występuje przy ostatniej odpowiedzi agenta z danego przebiegu na stronie, przy pozostałych jest pustą listą |
| POST | `/api/agent/v1/conversations/{id}/messages` | wysłanie wiadomości i start przebiegu (202) |
| POST | `/api/agent/v1/runs` | wysyłka według kontraktu `nexus-ai`: `conversation_id` (bez niego powstaje nowa rozmowa konta z `incognito`, `source_app` i `mode`; ponowienie z tym samym `Idempotency-Key` trafia do tej samej rozmowy), `source_app`, `mode` z rejestru `GET /modes` dozwolony dla `source_app` (inny daje 422), `input` (`text`, `file_refs` do 500, `voice`), `context_refs` do 50; odpowiedź 202 `{run_id, conversation_id, status, appended, replayed}`; w rozmowie z trwającym przebiegiem wiadomość staje się dopiskiem (`appended: true`); nagłówek `Idempotency-Key` (do 200 znaków) sprawia, że powtórzona wysyłka zwraca pierwszy przebieg (`replayed: true`) bez nowej wiadomości; `file_refs` wskazują dziś pliki agenta (`/files`), pliki Nexus Cloud dochodzą w części „wgrywanie plików” |
| GET | `/api/agent/v1/runs` | przebiegi konta od najnowszego bez rozmów incognito: `cursor` (z `next_cursor`), `limit` 1–200 (domyślnie 50), filtry `conversation_id`, `status` (`queued`, `running`, `done`, `failed`, `cancelled`), `from` i `to` (czas przyjęcia ISO 8601, `to` wyłącznie); pozycja jak `GET /runs/{id}` plus `conversation_title` i `source_app`; zły kursor daje 422 |
| GET | `/api/agent/v1/runs/{id}` | stan przebiegu: `id`, `conversation_id`, `status`, `error`, `end_reason`, `usage`, `start_s` (sekundy od przyjęcia do startu, `null` przed startem), `credits_charged` i `credit_limit_per_run` (`null` do czasu rozliczenia w usłudze kredytów), `created_at`, `started_at`, `finished_at`, `queue_position` (miejsce w kolejce przebiegu `queued`, inaczej `null`) |
| GET | `/api/agent/v1/modes` | tryby dozwolone dla `source_app` (domyślnie `agent`): `{items: [{id, name, description, owner, version}]}`; rejestr: `chat` (wszystkie aplikacje), `research` (`ai`, `agents`, `agent`), `code` (`workspace`), `site` (`builder`, `ai`) |
| POST | `/api/agent/v1/runs/{id}/cancel` | przerwanie przebiegu |
| POST | `/api/agent/v1/runs/{id}/messages` | dopisek do trwającego przebiegu (`text`, `file_refs`, opcjonalny `Idempotency-Key`); odpowiedź jak `POST /runs`; przebieg zakończony daje 409, cudzy 404 |
| GET | `/api/agent/v1/runs/{id}/events` | strumień zdarzeń przebiegu (SSE) |
| GET | `/health/live` | proces działa: `{"status": "ok"}` |
| GET | `/health/ready` | baza odpowiada na `SELECT 1` w ciągu 2 s: 200 `{"status": "ok", "version", "checks": {"database": "ok"}}`, inaczej 503 ze stanem `unavailable` |

Błędy mają postać RFC 9457 (`application/problem+json`) z katalogu `nexus_api_contracts.problems`: brak lub nieważny token daje 401 `authentication-required` (`reason=token_invalid`), brak zakresu 403 `forbidden` (`reason=scope`), nieznana trasa 404 `not-found`. Każda odpowiedź, także strumień SSE, niesie nagłówek `X-Request-Id` (wartość z żądania albo nowa).

## Konfiguracja
| Zmienna | Domyślnie | Znaczenie |
|---|---|---|
| `DANACO_NEXUS_2_ISSUER` | brak (wymagana) | wystawca tokenów `nexus-identity`; brak kończy start kodem 2 |
| `DANACO_NEXUS_2_JWKS_URL` | `<wystawca>/.well-known/jwks.json` | dokument kluczy publicznych |
| `DANACO_NEXUS_2_AGENT_API_PORT` | `9370` | port HTTP, zakres 1024–65535 |
| `DANACO_NEXUS_2_AGENT_VERSION` | wersja pakietu | wersja w `/health/ready` i w `nexus_agent_build_info` |
| `DANACO_NEXUS_2_AGENT_METRICS_PORT` | `9371` | port metryk (przedsionek: `9378`), zakres 1024–65535, inny niż port API |
| `DANACO_NEXUS_2_AGENT_COMMIT` | pusty | rewizja w `nexus_agent_build_info` |
| `DANACO_NEXUS_2_ENVIRONMENT` | pusty | środowisko w `nexus_agent_build_info` |

## Metryki
Port metryk wystawia wyłącznie `GET /metrics`. Nazwy według `docs/architecture/agent-nexus.md`, rozdział 14, wiersze 1–9:

| Metryka | Rodzaj | Etykiety |
|---|---|---|
| `nexus_agent_build_info` | gauge | `version`, `commit`, `env`, `process` (`api`) |
| `nexus_agent_dependency_up` | gauge | `dependency` (`postgres`, odczyt przy każdym pobraniu metryk) |
| `nexus_agent_http_requests_total` | counter | `method`, `route` (szablon ścieżki względem `/api/agent/v1`, na przykład `/runs/{run_id}`; bez dopasowania `unmatched`), `status_class` |
| `nexus_agent_http_request_duration_seconds` | histogram | `method`, `route` |
| `nexus_agent_http_requests_in_flight` | gauge | — |
| `nexus_agent_auth_failures_total` | counter | `reason` z problemu RFC 9457 (`session_missing`, `token_invalid`, `scope`) |
| `nexus_agent_premium_denied_total` | counter | `service` |
| `nexus_agent_db_pool_connections` | gauge | `state` (`in_use`, `idle`) |
| `nexus_agent_stream_connections` | gauge | `kind` (`sse`) |

Bazę, Redis, katalogi danych, Qdrant i sandbox czyta `nexus_agent.config.Settings` z pakietu `nexus-agent-domain`. Logi trafiają do pliku `api.log` w katalogu logów modułu.

## Testy
```
cd services/agent-api
../../.venv/bin/python -m pytest -q
```
Testy budują aplikację z bazą SQLite i weryfikatorem tokenów z kluczem ES256 w pamięci; sprawdzają odpowiedzi 401 i 403, montowanie tras pod `/api/agent/v1`, błędy `application/problem+json`, `X-Request-Id`, trasy zdrowia, walidację konfiguracji oraz metryki (licznik żądań według szablonu trasy bez identyfikatorów w etykietach, odmowy dostępu, stan bazy, brak `/metrics` na porcie API).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
