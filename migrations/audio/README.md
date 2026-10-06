# nexus-ai/migrations/audio

## Cel
Migracje schematu `media` bazy `nexus_audio` (Alembic); tabele i indeksy dodaje krok audio.03. Tabela wersji Alembic leży w schemacie `media`.

## Kto korzysta
Moduł audio, potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok audio.01 | tak |
| `alembic.ini`, `env.py`, `script.py.mako` | konfiguracja Alembic; adres bazy ze zmiennej `NEXUS_AUDIO_DATABASE_URL` | krok audio.03 | tak |
| `versions/` | rewizje migracji schematów `media` i `app` | krok audio.03 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
