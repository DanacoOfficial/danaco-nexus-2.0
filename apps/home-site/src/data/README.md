<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/home-site/src/data/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# apps/home-site/src/data

## Cel
Treść marketingowa Nexus Home, 10 aplikacji Free i stron `/`, `/apps` oraz jej schemat. Identyfikator, nazwa, adres i znak aplikacji pochodzą z rejestru aplikacji, ceny i limity z `cennik.json`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `products.json` | treść (wersja 2); teksty czeka akceptacja właściciela | danaco-official | tak |
| `products.schema.json` | schemat JSON 2020-12 treści | danaco-official | tak |
| `content.schema.json` | schemat eksportu treści `version: 2` (pomoc, wiedza, blog, strony) | danaco-official | tak |
| `portal-content-v1.json` | migawka dzisiejszego eksportu portalu (wersja 1), wejście adaptera do czasu eksportu z modułu pomocy | danaco-official | tak |
| `problems.snapshot.json` | migawka katalogu typów problemów z kontraktu platformy, do czasu pobrania z przypiętej wersji | danaco-official | tak |
| `problem-help.json` | teksty stron `/problemy/<typ>` (`help_title`, `help_action`), przejmowane przez pola kontraktu platformy | danaco-official | tak |
| `help-categories.json` | kategorie pomocy poza aplikacjami z `products.json` (konto, płatności, usługi Premium) | danaco-official | tak |
| `legal-content.json` | źródło treści dokumentów prawnych (`document`, `version`, `effective_from`, `content`); strony `/privacy`, `/regulamin`, `/cookies` i API Nexus Home | danaco-official | tak |
| `agent-tools.json` | katalog narzędzi Agenta Nexus dla `/premium/agent/tools` (eksport rejestru, do czasu modułu `agent` w `nexus-ai/kod` kopia z katalogu narzędzi Nexusa 1.0) | danaco-official | tak |
| `agent-tools.schema.json` | schemat katalogu narzędzi | danaco-official | tak |
| `site.json` | dane witryny: nazwa, język, opis, producent | danaco-official | tak |
| `seller.json` | dane sprzedawcy (Danaco Holding Group: adres, KRS, NIP, REGON) do dokumentów i stopki | danaco-official | tak |
| `sitemap.json` | nawigacja i struktura stron witryny | danaco-official | tak |
| `urls.production.json`, `urls.staging.json` | adresy etapów budowy: witryna, Nexus Home, indeksowanie | danaco-official | tak |
| `icon-aliases.json` | mapa nazw ikon na ikony systemu projektowego | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
