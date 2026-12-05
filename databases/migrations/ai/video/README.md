<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/video

## Cel
Migracje schematu `media` bazy `nexus_video` (Alembic); tabele i indeksy dodaje krok „Schemat media” planu video. Tabela wersji Alembic leży w schemacie `media`.

## Kto korzysta
Moduł video, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `alembic.ini` | konfiguracja Alembic; środowisko i szablon rewizji w `nexus_video_api.migration_env` (adres bazy ze zmiennej `DANACO_NEXUS_2_VIDEO_DATABASE_URL`), rewizje w `versions/` | danaco-official | tak |
| `versions/` | rewizje migracji schematów `media` i `app` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
