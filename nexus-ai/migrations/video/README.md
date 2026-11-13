# nexus-ai/migrations/video

## Cel
Migracje schematu `media` bazy `nexus_video` (Alembic); tabele i indeksy dodaje krok „Schemat media” planu video. Tabela wersji Alembic leży w schemacie `media`.

## Kto korzysta
Moduł video, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `alembic.ini` | konfiguracja Alembic; środowisko i szablon rewizji w `nexus_video_api.migration_env` (adres bazy ze zmiennej `NEXUS_VIDEO_DATABASE_URL`), rewizje w `versions/` | danaco-official | tak |
| `versions/` | rewizje migracji schematów `media` i `app` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
