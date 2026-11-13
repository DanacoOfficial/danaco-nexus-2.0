# platforma/apps/services/templates/postgres-ci

## Cel
Szablony jednostek klastra PostgreSQL 18 testowego CI (port 5435) i godzinowego sprzątania jego baz. Symbole `@NAZWA@` wypełnia `python -m services.render jednostki --szablony <ten katalog>` wartościami z `apps/server/values-postgres-ci.env`.

## Kto korzysta
`apps/services/render.py`, `apps/server/ci_cluster*.py`, krok „Klaster PostgreSQL testowy CI”, test `tests/test_ci_cluster_unit.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Klaster PostgreSQL testowy CI” | tak |
| `danaco-nexus-2-postgres-ci.service.template` | klaster testowy CI (port 5435, gniazdo w `/run/danaco-nexus-sockets/ci`, `fsync=off`, 3G/4G) | krok „Klaster PostgreSQL testowy CI” | tak |
| `danaco-nexus-2-postgres-ci-cleanup.service.template` | jednorazowe uruchomienie `cleanup.sql` kontem klastra | krok „Klaster PostgreSQL testowy CI” | tak |
| `danaco-nexus-2-postgres-ci-cleanup.timer.template` | uruchomienie sprzątania co godzinę | krok „Klaster PostgreSQL testowy CI” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
