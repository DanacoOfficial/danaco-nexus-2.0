# platforma/apps/services/templates

## Cel
Szablony jednostek systemd i plików usług. Każdy podkatalog to osobna grupa jednostek Nexusa 2.0 z własnym plikiem wartości w `apps/server/`; symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `python -m services.render jednostki --szablony <podkatalog> --wartosci <plik>`. Szablonów usług ani jednostek Nexusa 1.0 platforma nie zawiera: generuje je repozytorium Nexusa 1.0.

## Kto korzysta
`apps/services/render.py`, `apps/services/component_units.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `components/` | szablony jednostek składników Nexusa 2.0 (cel, migracje) renderowane z rejestru przez `component_units.py` | krok `platforma.E28` | tak |
| `postgres-production/` | szablon jednostki klastra PostgreSQL produkcji (port 5436, `apps/server/database_clusters.py`) | porządki platformy | tak |
| `indeks-python/` | szablon jednostki indeksu pakietów Pythona PEP 503 (127.0.0.1:4874, tylko odczyt) | krok `platforma.E35` | tak |
| `postgres-staging/` | szablon jednostki klastra PostgreSQL przedsionków (port 5434) | krok `platforma.E12` | tak |
| `postgres-ci/` | szablony jednostki klastra PostgreSQL testowego CI (port 5435) i sprzątania jego baz | krok `platforma.E32` | tak |
| `valkey-ecosystem/` | szablon konfiguracji instancji Valkey z plikiem ACL | krok `platforma.E13` | tak |
| `qdrant-ecosystem/` | szablon konfiguracji instancji Qdrant z `jwt_rbac: true` | krok `platforma.E14` | tak |
| `ecosystem-units/` | jednostki `danaco-nexus-2-qdrant-staging` i `danaco-nexus-2-valkey-staging` | krok `platforma.E14` | tak |
| `valkey-events/` | szablony konfiguracji i jednostki instancji szyny zdarzeń (AOF, `noeviction`) | krok `r04.R03` | tak |
| `powiadom/` | szablon `danaco-nexus-2-powiadom@.service` (`OnFailure` jednostek Nexusa 2.0; program `/usr/local/sbin/danaco-nexus-2-powiadom` do zainstalowania, opis w `powiadom/README.md`) | porządki prefiksu 2.0 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
