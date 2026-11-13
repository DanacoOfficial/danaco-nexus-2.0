# platforma/apps/services/templates/components

## Cel
Szablony jednostek systemd składników Nexusa 2.0 w środowiskach production, test i staging. Symbole `@NAZWA@` i wiersze warunkowe `@?NAZWA@` wypełnia `apps/services/component_units.py` wartościami z rejestru `components.json` i z układu środowiska.

## Kto korzysta
`nexus-platform services switch` i `services migrate`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `app.target.template` | cel składnika `danaco-nexus-2-<id>[-test\|-staging].target`, restartowany po przestawieniu | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `app-migrations.service.template` | jednostka migracji `danaco-nexus-2-<id>-migrations[-test\|-staging].service` uruchamiana rolą `_migrator` | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |

Szablony usług i workerów składników (`app-api`, `app-worker`) dopisuje krok „Usługi per składnik fundamentu” razem z wierszami `Wants=` w celu składnika.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
