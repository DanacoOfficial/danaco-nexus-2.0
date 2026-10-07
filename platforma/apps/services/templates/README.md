# platforma/apps/services/templates

## Cel
Szablony jednostek systemd i plików usług. W tym katalogu leżą szablony usług wspólnych serwera ns341156 (klaster PostgreSQL 5433, Valkey, Qdrant, LanguageTool, cel `danaco-nexus.target`, powiadomienie o awarii); symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `python -m services.render jednostki` wartościami z `apps/server/values-ns341156.env`. Szablony jednostek monolitu Nexusa 1.0 (API, worker, przedsionek, chmura, kontrola, raport marży) usunięto: generuje je repozytorium Nexusa 1.0.

## Kto korzysta
`apps/services/render.py`, `apps/services/component_units.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `danaco-nexus-postgres.service.template` | klaster PostgreSQL 5433 (produkcja Nexus 2.0, `apps/server/database_clusters.py`) | krok `platforma.E10` (przeniesione z nexus-ai) | tak |
| `danaco-nexus-valkey.service.template`, `danaco-nexus-qdrant.service.template`, `danaco-nexus-languagetool.service.template` | usługi wspólne serwera | krok `platforma.E10` | tak |
| `danaco-nexus.target.template` | cel uruchamiający usługi wspólne | krok `platforma.E10` | tak |
| `danaco-powiadom@.service.template` | powiadomienie e-mail o awarii jednostek usług wspólnych serwera ns341156 (Nexus 2.0 używa `powiadom/`) | krok `platforma.E10` | tak |
| `configs/` | szablony plików usług wspólnych (symbole `{{NAZWA}}`) | krok `platforma.E10` | tak |
| `components/` | szablony jednostek składników Nexusa 2.0 (cel, migracje) renderowane z rejestru przez `component_units.py` | krok `platforma.E28` | tak |
| `postgres-staging/` | szablon jednostki klastra PostgreSQL przedsionków (port 5434) | krok `platforma.E12` | tak |
| `postgres-ci/` | szablony jednostki klastra PostgreSQL testowego CI (port 5435) i sprzątania jego baz | krok `platforma.E32` | tak |
| `valkey-ecosystem/` | szablon konfiguracji instancji Valkey z plikiem ACL | krok `platforma.E13` | tak |
| `qdrant-ecosystem/` | szablon konfiguracji instancji Qdrant z `jwt_rbac: true` | krok `platforma.E14` | tak |
| `ecosystem-units/` | jednostki `danaco-nexus-2-qdrant-staging` i `danaco-nexus-2-valkey-staging` | krok `platforma.E14` | tak |
| `valkey-events/` | szablony konfiguracji i jednostki instancji szyny zdarzeń (AOF, `noeviction`) | krok `r04.R03` | tak |
| `powiadom/` | szablon `danaco-nexus-2-powiadom@.service` (`OnFailure` jednostek Nexusa 2.0; program `/usr/local/sbin/danaco-nexus-2-powiadom` do zainstalowania, opis w `powiadom/README.md`) | porządki prefiksu 2.0 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
