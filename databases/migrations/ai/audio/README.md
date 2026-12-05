<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/audio

## Cel
Migracje schematu `media` bazy `nexus_audio` (Alembic); tabele i indeksy dodaje krok „Transkrypcja plików w kolejce” planu audio. Tabela wersji Alembic leży w schemacie `media`.

## Kto korzysta
Moduł audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |

Konfigurację Alembic i rewizje schematów `media` i `app` zakłada krok „Transkrypcja plików w kolejce” planu audio.

## Sprzątanie
Zawartość zarządzana przez git.
