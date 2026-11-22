<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-cloud/apps/api

## Cel
Usługa API Nexus Cloud (`/api/cloud/v1`, Python 3.12, FastAPI). Szkielet usługi: dwa porty, tokeny, błędy problem+json, kontrola stanu, metryki, outbox z przekaźnikiem. Trasy plików i integrację z Nextcloud.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu, interfejs `apps/web`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `pyproject.toml` | pakiet `nexus-cloud-api`, członek obszaru roboczego `uv` | danaco-official | tak |
| `src/nexus_cloud/` | kod pakietu; `ports.py` trzyma porty 9290-9292 i prefiks tras | danaco-official | tak |
| `tests/` | testy jednostkowe usługi | danaco-official | tak |
| `src/nexus_cloud/settings.py` | ustawienia ze zmiennych środowiska, sekrety z plików `*_FILE` | danaco-official | tak |
| `src/nexus_cloud/app.py` | aplikacje FastAPI portu API i portu wewnętrznego | danaco-official | tak |
| `src/nexus_cloud/server.py` | uruchomienie obu nasłuchów w jednym procesie (`nexus-cloud-api`) | danaco-official | tak |
| `src/nexus_cloud/worker.py` | proces roboczy z przekaźnikiem outboksu (`nexus-cloud-worker`) | danaco-official | tak |
| `src/nexus_cloud/auth.py, errors.py, request_context.py` | tokeny i zakresy, błędy problem+json, `X-Request-Id` | danaco-official | tak |
| `src/nexus_cloud/api/, internal/, readiness/, scanning/` | trasy, kontrole gotowości i klient clamd | danaco-official | tak |
| `src/nexus_cloud/runtime.py, database.py, metrics.py, http_metrics.py, openapi.py` | zasoby procesu, baza, metryki i opis OpenAPI | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
