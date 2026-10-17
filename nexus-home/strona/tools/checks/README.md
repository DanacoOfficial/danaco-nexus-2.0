# nexus-home/strona/tools/checks

## Cel
Kontrole jakości witryny: `pnpm run check:content` (treść) i `pnpm run check:build` (zbudowane warianty, rozdz. 9.1), `pnpm run check:release` (progi wersji, rozdz. 9.2).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | witryna.06 | tak |
| `shared.mjs` | wczytywanie treści i przeglądanie napisów | witryna.06 | tak |
| `data-schema.mjs` | walidacja `products.json` i `agent-tools.json` schematami | witryna.06 | tak |
| `registry.mjs` | spójność identyfikatorów, rodzajów i obszarów | witryna.06 | tak |
| `free-without-ai.mjs` | zakaz słów o AI poza elementami premium | witryna.06 | tak |
| `language.mjs` | LanguageTool pl-PL (adres z `LANGUAGETOOL_URL`) i reguły redakcji na treści | witryna.06 | tak |
| `shared.mjs`, `html.mjs`, `stage-urls.mjs` | wspólne moduły kontroli | witryna.02 | tak |
| `prices.mjs`, `routes.mjs`, `cta.mjs`, `addresses.mjs`, `links.mjs`, `external-links.mjs`, `footer.mjs`, `placeholders.mjs`, `two-builds.mjs`, `html-valid.mjs` | kontrole warunków 9.1 na zbudowanych wariantach | witryna.02 | tak |
| `external-links-exceptions.json` | wyjątki sprawdzania odnośników zewnętrznych | witryna.02 | tak |
| `build-checks.mjs` | uruchamia wszystkie kontrole 9.1 | witryna.02 | tak |
| `release-check.mjs`, `release/` | kontrola wersji 9.2 z kodem wyjścia | witryna.02 | tak |
| `media.mjs` | pliki mediów użyte na stronach: wpis w manifeście, budżety R9, sumy przy dostępnym katalogu mediów | witryna.08 | tak |
| `tests/` | testy kontroli | witryna.02 | tak |
| `language-exceptions.json` | wyjątki języka: nazwy własne i uznane trafienia, z uzasadnieniem | witryna.06 | tak |
| `content-pages.mjs`, `feeds.mjs`, `search.mjs` | pokrycie stron treści, poprawność Atom i RSS, wyszukiwarka w Playwright | witryna.09 | tak |
| `legal.mjs` | strony dokumentów prawnych zawierają wszystkie sekcje, wersję i datę; adres siedziby tylko na `/kontakt` i w dokumentach prawnych | witryna.11 | tak |
| `form.mjs` | formularz `/kontakt` w Playwright z podstawionym API: 28 warunków (walidacja, 201, 422, 429, 403, 500, brak sieci, a11y) | witryna.11 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
