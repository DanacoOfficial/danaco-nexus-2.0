# nexus-ai/migrations/audio

## Cel
Migracje schematu `media` bazy `nexus_audio` (Alembic); tabele i indeksy dodaje krok „Transkrypcja plików w kolejce” planu audio. Tabela wersji Alembic leży w schemacie `media`.

## Kto korzysta
Moduł audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |

Konfigurację Alembic i rewizje schematów `media` i `app` zakłada krok „Transkrypcja plików w kolejce” planu audio.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
