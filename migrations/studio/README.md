# nexus-ai/migrations/studio

## Cel
Migracje schematu `studio` (Alembic). Tabela wersji `studio.alembic_version` leży w schemacie `studio`, więc moduł nie koliduje z migracjami innych modułów w tej samej bazie. Adres bazy: zmienna `NEXUS_STUDIO_DATABASE_URL` (np. `postgresql+psycopg://…`).

## Kto korzysta
Moduł studio, potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok studio.01 | tak |
| `alembic.ini` | konfiguracja Alembic | krok studio.03 | tak |
| `env.py` | środowisko Alembic (schemat i tabela wersji) | krok studio.03 | tak |
| `script.py.mako` | szablon nowej migracji | krok studio.03 | tak |
| `versions/` | migracje; `0001` tworzy `projects`, `assets`, `renders` | krok studio.03 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
