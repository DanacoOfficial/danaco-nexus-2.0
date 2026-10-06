# nexus-platform/apps/services/templates

## Cel
Szablony jednostek systemd serwera ns341156 (monolit Nexus AI i usługi wspólne). Symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `apps/services/render.py jednostki` wartościami z `apps/server/values-ns341156.env`.

## Kto korzysta
`apps/services/render.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `danaco-nexus-*.service.template` | usługi Nexusa: API, worker, przedsionek, PostgreSQL, Valkey, Qdrant, LanguageTool, chmura, kontrola cykliczna, raport marży | krok `platforma.E10` (przeniesione z nexus-ai) | tak |
| `danaco-nexus-*.timer.template` | zegary chmury, kontroli cyklicznej i raportu marży | krok `platforma.E10` | tak |
| `danaco-nexus.target.template` | cel uruchamiający usługi Nexusa | krok `platforma.E10` | tak |
| `danaco-powiadom@.service.template` | powiadomienie e-mail o awarii jednostki | krok `platforma.E10` | tak |
| `valkey-ecosystem/` | szablon konfiguracji instancji Valkey z plikiem ACL (ekosystem Nexus 2.0) | krok `platforma.E13` | tak |
| `valkey-events/` | szablony konfiguracji i jednostki instancji szyny zdarzeń (AOF, `noeviction`) | krok `r04.R03` | tak |
| `qdrant-ecosystem/` | szablon konfiguracji instancji Qdrant z `jwt_rbac: true` (ekosystem Nexus 2.0) | krok `platforma.E14` | tak |
| `ecosystem-units/` | jednostki `danaco-nexus-qdrant-staging` i `danaco-nexus-valkey-staging` (ekosystem Nexus 2.0) | krok `platforma.E14` | tak |
| `postgres-staging/` | szablon jednostki klastra PostgreSQL przedsionków (port 5434) | krok `platforma.E12` | tak |
| `postgres-ci/` | szablony jednostki klastra PostgreSQL testowego CI (port 5435) i sprzątania jego baz | krok `platforma.E32` | tak |
| `components/` | szablony jednostek składników Nexusa 2.0 (cel, migracje) renderowane z rejestru przez `component_units.py` | krok `platforma.E28` | tak |
| `configs/` | szablony plików usług (symbole `{{NAZWA}}`) | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
