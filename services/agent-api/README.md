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
Proces HTTP modułu Agent Nexus (FastAPI, Python 3.12, pakiet `agent-api-process`, polecenie `nexus-agent-api`). Nasłuchuje wyłącznie na `127.0.0.1`, domyślnie na porcie 9370. Obsługuje `/health/*` oraz trasy pakietu `nexus_agent_api` zamontowane pod `/api/agent/v1` (lista `routing.ROUTERS`).

Trasy wymagają tokenu `nexus-identity` (ES256, JWKS wystawcy) z odbiorcą `nexus-agent` i zakresem `nexus.agent` albo `nexus.assistant`. Kontem wywołującego jest `sub` tokenu (UUID). Token z wymiany RFC 8693 z roszczeniem `act` zapisuje przy rozmowie identyfikator klienta działającego w imieniu konta.

| Metoda | Trasa | Opis |
|---|---|---|
| GET | `/api/agent/v1/commands` | polecenia „/” dla menu pola wiadomości; `mode=chat` zawęża listę do trybu rozmowy |
| GET, POST | `/api/agent/v1/conversations` | lista rozmów konta; utworzenie rozmowy (201) |
| GET, PATCH, DELETE | `/api/agent/v1/conversations/{id}` | szczegóły z wiadomościami; zmiana tytułu; usunięcie |
| POST | `/api/agent/v1/conversations/{id}/messages` | wysłanie wiadomości i start przebiegu (202) |
| GET | `/api/agent/v1/runs/{id}` | stan przebiegu |
| POST | `/api/agent/v1/runs/{id}/cancel` | przerwanie przebiegu |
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
| `DANACO_NEXUS_2_AGENT_VERSION` | wersja pakietu | wersja w `/health/ready` |

Bazę, Redis, katalogi danych, Qdrant i sandbox czyta `nexus_agent.config.Settings` z pakietu `nexus-agent-domain`. Logi trafiają do pliku `api.log` w katalogu logów modułu.

## Testy
```
cd /danaco-nexus/danaco-projects/danaco-nexus-2.0/repository/services/agent-api
../../.venv/bin/python -m pytest -q
```
Testy budują aplikację z bazą SQLite i weryfikatorem tokenów z kluczem ES256 w pamięci; sprawdzają odpowiedzi 401 i 403, montowanie tras pod `/api/agent/v1`, błędy `application/problem+json`, `X-Request-Id`, trasy zdrowia i walidację konfiguracji.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
