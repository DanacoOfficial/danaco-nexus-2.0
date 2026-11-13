# nexus-home/strona/tools/checks

## Cel
Kontrole jakości witryny: `pnpm run check:content` (treść) i `pnpm run check:build` (zbudowane warianty, rozdział „Kontrola jakości budowy”), `pnpm run check:release` (progi wersji, rozdział „Kontrola wersji”).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Teksty witryny” | tak |
| `shared.mjs` | wczytywanie treści i przeglądanie napisów | krok „Teksty witryny” | tak |
| `data-schema.mjs` | walidacja `products.json` i `agent-tools.json` schematami | krok „Teksty witryny” | tak |
| `registry.mjs` | spójność identyfikatorów, rodzajów i obszarów | krok „Teksty witryny” | tak |
| `free-without-ai.mjs` | zakaz słów o AI poza elementami premium | krok „Teksty witryny” | tak |
| `language.mjs` | LanguageTool pl-PL (adres z `LANGUAGETOOL_URL`) i reguły redakcji na treści | krok „Teksty witryny” | tak |
| `shared.mjs`, `html.mjs`, `stage-urls.mjs` | wspólne moduły kontroli | krok „Potok kontroli jakości witryny” | tak |
| `prices.mjs`, `routes.mjs`, `cta.mjs`, `addresses.mjs`, `links.mjs`, `external-links.mjs`, `footer.mjs`, `placeholders.mjs`, `two-builds.mjs`, `html-valid.mjs` | kontrole warunków jakości budowy na zbudowanych wariantach | krok „Potok kontroli jakości witryny” | tak |
| `external-links-exceptions.json` | wyjątki sprawdzania odnośników zewnętrznych | krok „Potok kontroli jakości witryny” | tak |
| `build-checks.mjs` | uruchamia wszystkie kontrole jakości budowy | krok „Potok kontroli jakości witryny” | tak |
| `release-check.mjs`, `release/` | kontrola wersji z kodem wyjścia | krok „Potok kontroli jakości witryny” | tak |
| `media.mjs` | pliki mediów użyte na stronach: wpis w manifeście, limity rozmiaru mediów, sumy przy dostępnym katalogu mediów | krok „Strony usług Premium” | tak |
| `tests/` | testy kontroli | krok „Potok kontroli jakości witryny” | tak |
| `language-exceptions.json` | wyjątki języka: nazwy własne i uznane trafienia, z uzasadnieniem | krok „Teksty witryny” | tak |
| `content-pages.mjs`, `feeds.mjs`, `search.mjs` | pokrycie stron treści, poprawność Atom i RSS, wyszukiwarka w Playwright | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `legal.mjs` | strony dokumentów prawnych zawierają wszystkie sekcje, wersję i datę; adres siedziby tylko na `/kontakt` i w dokumentach prawnych | krok „Strona kontaktu i dokumenty prawne” | tak |
| `form.mjs` | formularz `/kontakt` w Playwright z podstawionym API: 28 warunków (walidacja, 201, 422, 429, 403, 500, brak sieci, a11y) | krok „Strona kontaktu i dokumenty prawne” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
