<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/apps/builder-hosting

## Cel
Punkt wejścia: proces publikujący wdrożone strony modułu builder; składa aplikację z pakietów `packages/builder/`.

## Kto korzysta
Jednostki systemd modułu builder (`deploy/systemd/`), testy, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `pyproject.toml` | pakiet procesu i polecenie startowe | danaco-official | tak |
| `src/builder_hosting_process/` | uruchomienie procesu | danaco-official | tak |
| `tests/` | testy uruchomienia procesu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
