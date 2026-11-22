<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/deploy/systemd

## Cel
Jednostki systemd modułu builder (API, publikacja stron, proces roboczy) dla produkcji i przedsionka, w układzie `nexus-ai/{produkcja,przedsionek}/aplikacja` (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0” z `architektura-nexus.md`).

## Kto korzysta
Platforma przy wdrożeniu aplikacji `nexus-ai`, test `tests/deploy/test_systemd_units.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-builder*.service` | jednostki produkcji i przedsionka (`-staging`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
