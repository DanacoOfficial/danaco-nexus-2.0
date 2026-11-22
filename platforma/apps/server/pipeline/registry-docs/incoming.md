<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# environments/pipeline/wydania/incoming

## Cel
Skrzynka przyjęć artefaktów aplikacji (rozstrzygnięcie „Wydanie całej aplikacji”). `nexus-releases artifact build` składa przesyłkę w `work/nexus-<aplikacja>--<wersja>/`, a po zapisaniu wszystkich plików przenosi katalog `rename(2)` do `ready/`. Niepusty `ready/` uruchamia `danaco-nexus-2-releases-intake.path`, a ta jednostka usługę przyjęcia, która widzi wyłącznie kompletne przesyłki.

## Kto korzysta
`nexus-releases` i `nexus-build` (zapis do `work/` i przeniesienie do `ready/`), `nexus-pipeline` (przyjęcie: `nexus-releases accept --all`), właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `work/` | przesyłki w trakcie zapisu, `nexus-pipeline:nexus-intake` 2770; wpisy starsze niż 6 h usuwa `danaco-nexus-2-releases-intake-cleanup.timer` | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `ready/` | kompletne przesyłki po `rename(2)`, `nexus-pipeline:nexus-intake` 2770 | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |

## Sprzątanie
`work/` czyści timer po 6 h (przez kosz serwera). `ready/` opróżnia przyjęcie po zapisaniu wersji w rejestrze (`environments/pipeline/wydania/apps/`).
