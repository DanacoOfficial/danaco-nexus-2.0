# nexus-ai/migrations/video

## Cel
Migracje schematu `media` bazy `nexus_video` (Alembic); tabele i indeksy dodaje krok video.03. Tabela wersji Alembic leży w schemacie `media`.

## Kto korzysta
Moduł video, potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok video.01 | tak |
| `alembic.ini`, `env.py`, `script.py.mako` | konfiguracja Alembic; adres bazy ze zmiennej `NEXUS_VIDEO_DATABASE_URL` | krok video.03 | tak |
| `versions/` | rewizje migracji schematów `media` i `app` | krok video.03 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
