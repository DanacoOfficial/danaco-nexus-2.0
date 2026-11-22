<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates

## Cel
Szablony jednostek systemd i plików usług. Każdy podkatalog to osobna grupa jednostek Nexusa 2.0 z własnym plikiem wartości w `apps/server/`; symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `python -m services.render jednostki --szablony <podkatalog> --wartosci <plik>`. Szablonów usług ani jednostek Nexusa 1.0 platforma nie zawiera: generuje je repozytorium Nexusa 1.0.

## Kto korzysta
`apps/services/render.py`, `apps/services/component_units.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `components/` | szablony jednostek składników Nexusa 2.0 (cel, migracje) renderowane z rejestru przez `component_units.py` | danaco-official | tak |
| `postgres-production/` | szablon jednostki klastra PostgreSQL produkcji (port 5436, `apps/server/database_clusters.py`) | danaco-official | tak |
| `indeks-python/` | szablon jednostki indeksu pakietów Pythona PEP 503 (127.0.0.1:4874, tylko odczyt) | danaco-official | tak |
| `postgres-staging/` | szablon jednostki klastra PostgreSQL przedsionków (port 5434) | danaco-official | tak |
| `postgres-ci/` | szablony jednostki klastra PostgreSQL testowego CI (port 5435) i sprzątania jego baz | danaco-official | tak |
| `valkey-ecosystem/` | szablon konfiguracji instancji Valkey z plikiem ACL | danaco-official | tak |
| `qdrant-ecosystem/` | szablon konfiguracji instancji Qdrant z `jwt_rbac: true` | danaco-official | tak |
| `ecosystem-units/` | jednostki `danaco-nexus-2-qdrant-staging` i `danaco-nexus-2-valkey-staging` | danaco-official | tak |
| `valkey-events/` | szablony konfiguracji i jednostki instancji szyny zdarzeń (AOF, `noeviction`) | danaco-official | tak |
| `powiadom/` | szablon `danaco-nexus-2-powiadom@.service` (`OnFailure` jednostek Nexusa 2.0; program `/usr/local/sbin/danaco-nexus-2-powiadom` do zainstalowania, opis w `powiadom/README.md`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
