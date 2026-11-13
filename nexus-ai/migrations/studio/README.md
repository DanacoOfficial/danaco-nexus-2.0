# nexus-ai/migrations/studio

## Cel
Migracje schematu `studio` (Alembic). Tabela wersji `studio.alembic_version` leży w schemacie `studio`, więc moduł nie koliduje z migracjami innych modułów w tej samej bazie. Adres bazy: zmienna `NEXUS_STUDIO_DATABASE_URL` (np. `postgresql+psycopg://…`).

## Kto korzysta
Moduł studio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `alembic.ini` | konfiguracja Alembic; środowisko (schemat i tabela wersji) i szablon rewizji w `nexus_studio_api.migration_env`, rewizje w `versions/` | danaco-official | tak |
| `versions/` | migracje; `0001` tworzy `projects`, `assets`, `renders` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
