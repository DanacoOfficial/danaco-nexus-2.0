# nexus-ai/migrations/workspace

## Cel
Migracje schematu `workspace` bazy PostgreSQL `nexus_workspace` modułu workspace (Alembic). Każda migracja ma w pierwszym wierszu nagłówek `# phase: expand|contract|data`; faza `expand` zawiera wyłącznie zmiany addytywne.

## Kto korzysta
Polecenie `nexus-workspace-migrate` (rola bazy `nexus_workspace_migrator`, tylko jednostka migracji), potok wydań `nexus-releases`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Baza nexus_workspace” planu workspace | tak |
| `versions/` | rewizje Alembic modułu; ścieżka w zmiennej `WORKSPACE_MIGRATIONS_PATH` | kroki planu | tak |

Środowisko Alembic (`env.py`, szablon rewizji) leży w pakiecie `packages/workspace/api` (`nexus_workspace_api/migration_env`), tablica wersji w schemacie `workspace`.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
