<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/chat-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# chat-api

## Cel
Usługa API Nexus Chat (FastAPI, Python 3.12). Port API (domyślnie 9350) obsługuje `/health/*` i `/api/chat/v1/*`; port wewnętrzny (domyślnie 9351) obsługuje `/metrics` i `/api/chat/v1/internal/*`. Obydwa nasłuchują wyłącznie na `127.0.0.1`. Kod pakietu `nexus_chat` ma warstwy `routes`, `service` i `repository`.

## Wymagania
- Python 3.12 i `uv`;
- pakiety kontraktów z korzenia repozytorium: `packages/api-contracts-python`, `packages/app-contract-python`, `packages/events-python` (obszar roboczy `uv` w korzeniu);
- PostgreSQL dostępny pod adresem z pliku wskazanego zmienną `DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE`.

## Szybki start
```
uv sync --all-packages
DANACO_NEXUS_2_ENVIRONMENT=development \
DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE=/ścieżka/do/pliku-z-adresem-bazy \
uv run nexus-chat-api
```

## Budowa i testy
Polecenia uruchamia się w katalogu `services/chat-api`:
```
uv run pytest
uv run ruff check .
uv run mypy
uv run python ../../tools/chat-generate-openapi.py
```
Ostatnie polecenie zapisuje `contracts/schemas/chat/openapi.json`; test `tests/contract/test_openapi.py` sprawdza, czy plik zgadza się z kodem. Testy nie wymagają działającej bazy ani usług zewnętrznych.

## Zmienne środowiska
| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DANACO_NEXUS_2_ENVIRONMENT` | nazwa środowiska (wymagana) | brak |
| `DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE` | plik z adresem bazy; ścieżka względna liczona od `CREDENTIALS_DIRECTORY` (wymagana) | brak |
| `DANACO_NEXUS_2_CHAT_API_PORT` | port API (1024-65535) | 9350 |
| `DANACO_NEXUS_2_CHAT_INTERNAL_PORT` | port wewnętrzny (1024-65535, różny od portu API) | 9351 |
| `DANACO_NEXUS_2_CHAT_VERSION` | wersja zgłaszana w metrykach | wersja pakietu |
| `CREDENTIALS_DIRECTORY` | katalog plików z sekretami | pusty |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/nexus_chat/` | kod usługi: konfiguracja, baza, aplikacje, trasy, usługi, repozytoria |
| `tests/` | testy jednostkowe (`unit`, `api`) i kontraktowe (`contract`); `support/` — pomocnicze fabryki |
| `pyproject.toml`, `ruff.toml` | pakiet `nexus-chat-api`, konfiguracja testów, typów i reguł ruff |

Kontrakty usługi leżą w `contracts/schemas/chat/` (`openapi.json`, `events.json`, `premium-extensions.json`, `app-manifest.json`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
