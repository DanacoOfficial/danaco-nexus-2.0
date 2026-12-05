<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/ai/video/versions

## Cel
Rewizje Alembic schematu `media` modułu video.

## Kto korzysta
Polecenie migracji modułu video, testy `tests/video/db`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `000N_*.py` | rewizje schematu w kolejności numerów (projekty i osie czasu, rendery, głosy i transkrypcje, prywatność i zużycie, skrzynka zdarzeń, RLS) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowa rewizja dostaje kolejny numer.
