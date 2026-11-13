# nexus-home/strona/apps/web/src/data

## Cel
Treść marketingowa Nexus Home, 10 aplikacji Free i stron `/`, `/aplikacje` oraz jej schemat. Identyfikator, nazwa, adres i znak aplikacji pochodzą z rejestru aplikacji, ceny i limity z `cennik.json`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Teksty witryny” | tak |
| `products.json` | treść (wersja 2); teksty czeka akceptacja właściciela | krok „Teksty witryny” | tak |
| `products.schema.json` | schemat JSON 2020-12 treści | krok „Teksty witryny” | tak |
| `content.schema.json` | schemat eksportu treści `version: 2` (pomoc, wiedza, blog, strony) | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `portal-content-v1.json` | migawka dzisiejszego eksportu portalu (wersja 1), wejście adaptera do czasu eksportu z modułu pomocy | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `problems.snapshot.json` | migawka katalogu typów problemów z kontraktu platformy, do czasu pobrania z przypiętej wersji | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `problem-help.json` | teksty stron `/problemy/<typ>` (`help_title`, `help_action`), przejmowane przez pola kontraktu platformy | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `help-categories.json` | kategorie pomocy poza aplikacjami z `products.json` (konto, płatności, usługi Premium) | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `legal-content.json` | źródło treści dokumentów prawnych (`document`, `version`, `effective_from`, `content`); strony `/prywatnosc`, `/regulamin`, `/cookies` i API Nexus Home | krok „Strona kontaktu i dokumenty prawne” | tak |
| `agent-tools.json` | katalog narzędzi Agenta Nexus dla `/premium/agent/narzedzia` (eksport rejestru, do czasu modułu `agent` w `nexus-ai/kod` kopia z katalogu narzędzi Nexusa 1.0) | krok „Strony usług Premium” | tak |
| `agent-tools.schema.json` | schemat katalogu narzędzi | krok „Strony usług Premium” | tak |
| `site.json` | dane witryny: nazwa, język, opis, producent | kroki „Potok kontroli jakości witryny” i „Strona kontaktu i dokumenty prawne” | tak |
| `seller.json` | dane sprzedawcy (Danaco Holding Group: adres, KRS, NIP, REGON) do dokumentów i stopki | krok „Potok kontroli jakości witryny” | tak |
| `sitemap.json` | nawigacja i struktura stron witryny | kroki „Potok kontroli jakości witryny” i „Strony usług Premium” | tak |
| `urls.production.json`, `urls.staging.json` | adresy etapów budowy: witryna, Nexus Home, indeksowanie | krok „Potok kontroli jakości witryny” | tak |
| `icon-aliases.json` | mapa nazw ikon na ikony systemu projektowego | krok „Potok kontroli jakości witryny” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
