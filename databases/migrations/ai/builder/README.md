<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/builder

## Cel
Migracje schematu `builder` bazy PostgreSQL modułu builder (Alembic). Każda migracja ma w pierwszych wierszach nagłówek `# phase: expand|contract|data`; faza `expand` zawiera wyłącznie zmiany addytywne (kontrola jakości 20).

## Kto korzysta
Polecenie `nexus-builder-migrate` (rola bazy `nexus_builder_migrator`, tylko jednostka migracji), potok wydań `nexus-releases`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `versions/` | rewizje Alembic modułu (od kroku „Schemat builder” planu builder); ścieżka w zmiennej `DANACO_NEXUS_2_BUILDER_MIGRATIONS_PATH` | danaco-official | tak |

Środowisko Alembic (`env.py`, szablon rewizji) leży w pakiecie `packages/builder/api` (`nexus_builder_api/migration_env`), tablica wersji w schemacie `builder`.

## Sprzątanie
Zawartość zarządzana przez git.
