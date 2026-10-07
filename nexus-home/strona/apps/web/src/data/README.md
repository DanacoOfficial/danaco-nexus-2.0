# nexus-home/strona/apps/web/src/data

## Cel
Treść marketingowa Nexus Home, 10 aplikacji Free i stron `/`, `/aplikacje` oraz jej schemat. Identyfikator, nazwa, adres i znak aplikacji pochodzą z rejestru aplikacji, ceny i limity z `cennik.json`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | witryna.06 | tak |
| `products.json` | treść (wersja 2); teksty czeka akceptacja właściciela | witryna.06 | tak |
| `products.schema.json` | schemat JSON 2020-12 treści | witryna.06 | tak |
| `content.schema.json` | schemat eksportu treści `version: 2` (pomoc, wiedza, blog, strony) | witryna.09 | tak |
| `portal-content-v1.json` | migawka dzisiejszego eksportu portalu (wersja 1), wejście adaptera do czasu eksportu z modułu pomocy | witryna.09 | tak |
| `problems.snapshot.json` | migawka katalogu typów problemów z kontraktu platformy, do czasu pobrania z przypiętej wersji | witryna.09 | tak |
| `problem-help.json` | teksty stron `/problemy/<typ>` (`help_title`, `help_action`), przejmowane przez pola kontraktu platformy | witryna.09 | tak |
| `help-categories.json` | kategorie pomocy poza aplikacjami z `products.json` (konto, płatności, usługi Premium) | witryna.09 | tak |
| `legal-content.json` | źródło treści dokumentów prawnych (`document`, `version`, `effective_from`, `content`); strony `/prywatnosc`, `/regulamin`, `/cookies` i API Nexus Home | witryna.11 | tak |
| `agent-tools.json` | katalog narzędzi Agenta Nexus dla `/premium/agent/narzedzia` (eksport rejestru, do czasu modułu `agent` w `nexus-ai/kod` kopia z katalogu narzędzi Nexusa 1.0) | witryna.08 | tak |
| `agent-tools.schema.json` | schemat katalogu narzędzi | witryna.08 | tak |
| `site.json` | dane witryny: nazwa, język, opis, producent | witryna.02, witryna.11 | tak |
| `seller.json` | dane sprzedawcy (Danaco Holding Group: adres, KRS, NIP, REGON) do dokumentów i stopki | witryna.02 | tak |
| `sitemap.json` | nawigacja i struktura stron witryny | witryna.02, witryna.08 | tak |
| `urls.production.json`, `urls.staging.json` | adresy etapów budowy: witryna, Nexus Home, indeksowanie | witryna.02 | tak |
| `icon-aliases.json` | mapa nazw ikon na ikony systemu projektowego | witryna.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
