<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           contracts/schemas/extensions/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# contracts/schemas/extensions

## Cel
Schematy punktów rozszerzeń Premium (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”): deklaracja aplikacji Free i Nexus Home, rejestracja działań w usłudze Premium oraz lista celów usług Premium generowana z rejestru aplikacji.

## Kto korzysta
Biblioteka `nexus-app-contract` (polecenie `nexus-contract`), budowa główna `nexus-home`, repozytoria aplikacji Free (kontrola jakości), usługi Premium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home | danaco-official | tak |
| `extensions.schema.json` | schemat `extensions.json` usługi Premium | danaco-official | tak |
| `extensions-registry.schema.json` | schemat `registry/extensions.json` składanego przez budowę główną z deklaracji i rejestracji | danaco-official | tak |
| `funnel-catalog.schema.json` | schemat katalogu punktów styku lejka dla `build-registry --catalog` | danaco-official | tak |
| `premium-targets.schema.json` | schemat `premium-targets.json`: hosty i prefiksy tras usług Premium (kontrole przeglądarkowa i serwerowa ochrony „Free bez AI”) | danaco-official | tak |
| `fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
