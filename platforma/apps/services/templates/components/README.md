<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/components

## Cel
Szablony jednostek systemd składników Nexusa 2.0 w środowiskach production, test i staging. Symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `apps/services/component_units.py` wartościami z rejestru `components.json` i z układu środowiska.

## Kto korzysta
`nexus-platform services switch` i `services migrate`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `app.target.template` | cel składnika `danaco-nexus-2-<id>[-test\|-staging].target`, restartowany po przestawieniu | danaco-official | tak |
| `app-migrations.service.template` | jednostka migracji `danaco-nexus-2-<id>-migrations[-test\|-staging].service` uruchamiana rolą `_migrator` | danaco-official | tak |

Szablony usług i workerów składników (`app-api`, `app-worker`) dopisuje krok „Usługi per składnik fundamentu” razem z wierszami `Wants=` w celu składnika.

## Sprzątanie
Zawartość zarządzana przez git.
