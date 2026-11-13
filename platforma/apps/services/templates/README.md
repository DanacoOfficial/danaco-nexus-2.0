# platforma/apps/services/templates

## Cel
Szablony jednostek systemd i plików usług. Każdy podkatalog to osobna grupa jednostek Nexusa 2.0 z własnym plikiem wartości w `apps/server/`; symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `python -m services.render jednostki --szablony <podkatalog> --wartosci <plik>`. Szablonów usług ani jednostek Nexusa 1.0 platforma nie zawiera: generuje je repozytorium Nexusa 1.0.

## Kto korzysta
`apps/services/render.py`, `apps/services/component_units.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet nexus-platform” | tak |
| `components/` | szablony jednostek składników Nexusa 2.0 (cel, migracje) renderowane z rejestru przez `component_units.py` | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `postgres-production/` | szablon jednostki klastra PostgreSQL produkcji (port 5436, `apps/server/database_clusters.py`) | porządki platformy | tak |
| `indeks-python/` | szablon jednostki indeksu pakietów Pythona PEP 503 (127.0.0.1:4874, tylko odczyt) | krok „Rejestr pakietów (architektura-nexus.md, załącznik „Rejestr pakietów”)” | tak |
| `postgres-staging/` | szablon jednostki klastra PostgreSQL przedsionków (port 5434) | krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)” | tak |
| `postgres-ci/` | szablony jednostki klastra PostgreSQL testowego CI (port 5435) i sprzątania jego baz | krok „Klaster PostgreSQL testowy CI” | tak |
| `valkey-ecosystem/` | szablon konfiguracji instancji Valkey z plikiem ACL | krok „Valkey z ACL na środowisko” | tak |
| `qdrant-ecosystem/` | szablon konfiguracji instancji Qdrant z `jwt_rbac: true` | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `ecosystem-units/` | jednostki `danaco-nexus-2-qdrant-staging` i `danaco-nexus-2-valkey-staging` | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `valkey-events/` | szablony konfiguracji i jednostki instancji szyny zdarzeń (AOF, `noeviction`) | krok „Instancje szyny” | tak |
| `powiadom/` | szablon `danaco-nexus-2-powiadom@.service` (`OnFailure` jednostek Nexusa 2.0; program `/usr/local/sbin/danaco-nexus-2-powiadom` do zainstalowania, opis w `powiadom/README.md`) | porządki prefiksu 2.0 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
