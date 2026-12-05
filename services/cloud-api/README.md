<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/cloud-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# cloud-api

## Cel
Usługa API Nexus Cloud (`/api/cloud/v1`, Python 3.12, FastAPI): pliki, udostępnianie i dysk z gośćmi nad instancją Nextcloud. Dwa porty (API 9290, wewnętrzny 9291), tokeny, błędy `problem+json`, kontrola stanu (`/health/live`, `/health/ready`), metryki, skaner antywirusowy clamd oraz proces roboczy `nexus-cloud-worker` z przekaźnikiem tabeli wychodzących zdarzeń do strumienia Valkey.

## Wymagania
- Python 3.12 i `uv`;
- pakiety kontraktów z korzenia repozytorium: `packages/api-contracts-python`, `packages/events-python`;
- usługi zewnętrzne: PostgreSQL, Valkey, Nextcloud, clamd i dostawca tokenów (JWKS);
- testy integracyjne uruchamiają własne instancje PostgreSQL (`initdb`, `pg_ctl`), Valkey (`valkey-server`) i clamd; gdy programu brak w `PATH`, odpowiednie testy są pomijane.

## Szybki start
```
uv sync --all-packages
uv run nexus-cloud-api       # API i port wewnętrzny
uv run nexus-cloud-worker    # przekaźnik wychodzących zdarzeń
```
Zmienne środowiska podano poniżej. Migracje bazy: `databases/migrations/cloud/` (Alembic):
```
alembic -c databases/migrations/cloud/alembic.ini upgrade head
```
Migracje łączą się rolą migracyjną ze zmiennych `PG*` biblioteki libpq.

## Budowa i testy
W katalogu `services/cloud-api`:
```
uv run pytest
uv run ruff check .
uv run mypy
uv run python ../../tools/cloud-generate-openapi.py
```
Ostatnie polecenie zapisuje `contracts/schemas/cloud/openapi.json`; test `tests/test_openapi.py` sprawdza zgodność pliku z kodem.

## Zmienne środowiska
| Zmienna | Znaczenie |
|---|---|
| `DANACO_NEXUS_2_ISSUER` | wystawca tokenów (wymagana) |
| `DANACO_NEXUS_2_JWKS_URL` | adres zestawu kluczy; domyślnie `<DANACO_NEXUS_2_ISSUER>/.well-known/jwks.json` |
| `DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE` | plik z adresem bazy (wymagana) |
| `DANACO_NEXUS_2_CLOUD_NEXTCLOUD_URL` | adres instancji Nextcloud (wymagana) |
| `DANACO_NEXUS_2_CLOUD_CLAMD_SOCKET` | gniazdo clamd (wymagana) |
| `DANACO_NEXUS_2_CLOUD_API_PORT`, `DANACO_NEXUS_2_CLOUD_INTERNAL_PORT` | porty nasłuchu (domyślnie 9290 i 9291, tylko `127.0.0.1`) |
| `DANACO_NEXUS_2_CLOUD_PROBE_USER`, `DANACO_NEXUS_2_CLOUD_PROBE_PASSWORD_FILE` | konto kontroli głębokiej (`kind=heavy`) |
| `DANACO_NEXUS_2_CLOUD_VERSION` | wersja zgłaszana w metrykach; domyślnie wersja pakietu |
| `CREDENTIALS_DIRECTORY` | katalog plików z sekretami; ścieżki względne zmiennych `*_FILE` liczy się od niego |
| zmienne magistrali zdarzeń | nazwy definiuje pakiet `nexus-events` (`nexus_events.config`): środowisko, gniazdo Valkey, użytkownik i hasło |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/nexus_cloud/` | kod: `settings.py`, `app.py`, `server.py`, `worker.py`, `auth.py`, `errors.py`, `api/`, `internal/`, `readiness/`, `scanning/` |
| `tests/` | testy usługi (`support/` — instancje PostgreSQL, Valkey i clamd oraz lokalni wystawcy tokenów) i kontraktowe (`contract/`) |
| `pyproject.toml`, `ruff.toml` | pakiet `nexus-cloud-api`, konfiguracja testów, typów i reguł ruff |

Kontrakty usługi leżą w `contracts/schemas/cloud/`, migracje w `databases/migrations/cloud/`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
