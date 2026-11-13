# nexus-ai/migrations/builder

## Cel
Migracje schematu `builder` bazy PostgreSQL modułu builder (Alembic). Każda migracja ma w pierwszych wierszach nagłówek `# phase: expand|contract|data`; faza `expand` zawiera wyłącznie zmiany addytywne (kontrola jakości 20).

## Kto korzysta
Polecenie `nexus-builder-migrate` (rola bazy `nexus_builder_migrator`, tylko jednostka migracji), potok wydań `nexus-releases`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Repozytorium nexus-builder” planu builder | tak |
| `versions/` | rewizje Alembic modułu (od kroku „Schemat builder” planu builder); ścieżka w zmiennej `BUILDER_MIGRATIONS_PATH` | kroki planu | tak |

Środowisko Alembic (`env.py`, szablon rewizji) leży w pakiecie `packages/builder/api` (`nexus_builder_api/migration_env`), tablica wersji w schemacie `builder`.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
