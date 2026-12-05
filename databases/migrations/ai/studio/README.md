<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/studio

## Cel
Migracje schematu `studio` (Alembic). Tabela wersji `studio.alembic_version` leży w schemacie `studio`, więc moduł nie koliduje z migracjami innych modułów w tej samej bazie. Adres bazy: zmienna `DANACO_NEXUS_2_STUDIO_DATABASE_URL` (na przykład `postgresql+psycopg://…`).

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
