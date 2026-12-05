<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/ai-builder-worker/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# services/ai-builder-worker

## Cel
Punkt wejścia: proces roboczy modułu builder (zadania w tle); składa aplikację z pakietów `packages/builder/`.

## Kto korzysta
Jednostki systemd modułu builder (`deploy/systemd/`), testy, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `pyproject.toml` | pakiet procesu i polecenie startowe | danaco-official | tak |
| `src/builder_worker_process/` | uruchomienie procesu | danaco-official | tak |
| `tests/` | testy uruchomienia procesu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
