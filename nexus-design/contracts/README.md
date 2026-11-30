<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-design/contracts

## Cel
Kopie kontraktów platformy, na których opiera się powłoka `@nexus/design-shell`: schemat `ShellContext` v1 z plikami wzorcowymi, katalog problemów RFC 9457 i schemat deklaracji punktów rozszerzeń. Galeria i testy walidują nimi odpowiedzi atrapy BFF, a test kontraktowy sprawdza `extensions/premium.json`.

## Kto korzysta
Testy i galeria `nexus-design` (`apps/gallery`, `packages/shell`), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 (kopia z `umowy/contracts/shell-context.schema.json`) | danaco-official | tak |
| `shell-context/valid/*.json` | konteksty poprawne: Free, próbne, niepotwierdzone, Premium, członek Business, rozliczenia niedostępne | danaco-official | tak |
| `shell-context/invalid/*.json` | konteksty odrzucane przez schemat | danaco-official | tak |
| `problems.json` | katalog typów problemów (`wymagany-premium`, `limit-planu`, …) | danaco-official | tak |
| `premium-extensions.schema.json` | schemat pliku `extensions/premium.json` aplikacji | danaco-official | tak |

Źródłem prawdy jest `umowy/contracts/` (przykłady kontekstu leżą tam w `shell-context/fixtures/{valid,invalid}`, schemat rozszerzeń w `extensions/premium-extensions.schema.json`); pliki kopiuje się bez zmian (są w `.prettierignore`), a rozbieżność poprawia się przez ponowne skopiowanie.

## Sprzątanie
Zawartość zarządzana przez git.
