<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# umowy/contracts/examples

## Cel
Pliki przykładowe kontraktów: rejestr aplikacji, manifest repozytorium, deklaracje rozszerzeń Premium aplikacji, lista celów Premium i adresy etapów. Testy w `umowy/tests/` sprawdzają je schematami.

## Kto korzysta
Testy umów, testy pakietów kontraktowych, budowa rejestru aplikacji, autorzy deklaracji aplikacji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `apps.json` | przykład rejestru aplikacji | danaco-official | tak |
| `app.manifest.json` | szablon manifestu repozytorium z interfejsem | danaco-official | tak |
| `premium-extensions.<aplikacja>.json` | deklaracje punktów rozszerzeń Premium aplikacji Free i Nexus Home | danaco-official | tak |
| `extensions.agent.json` | rejestracja działań usługi Premium Agent | danaco-official | tak |
| `premium-targets.json` | lista celów Premium generowana `nexus-contract premium-targets`, porównywana w testach | danaco-official | tak |
| `urls-subdomains/` | adresy etapów w wariancie poddomen (obowiązujący) | danaco-official | tak |
| `urls-paths/` | adresy etapów w wariancie ścieżek (wariant rozważany w planie migracji) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. `premium-targets.json` odtwarza się poleceniem `nexus-contract premium-targets`.
