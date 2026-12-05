<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/home-site-checks/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/home-site-checks

## Cel
Kontrole jakości witryny: `pnpm run check:content` (treść) i `pnpm run check:build` (zbudowane warianty, rozdział „Kontrola jakości budowy”), `pnpm run check:release` (progi wersji, rozdział „Kontrola wersji”).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `shared.mjs` | wczytywanie treści i przeglądanie napisów | danaco-official | tak |
| `data-schema.mjs` | walidacja `products.json` i `agent-tools.json` schematami | danaco-official | tak |
| `registry.mjs` | spójność identyfikatorów, rodzajów i obszarów | danaco-official | tak |
| `free-without-ai.mjs` | zakaz słów o AI poza elementami premium | danaco-official | tak |
| `language.mjs` | LanguageTool pl-PL (adres z `LANGUAGETOOL_URL`) i reguły redakcji na treści | danaco-official | tak |
| `shared.mjs`, `html.mjs`, `stage-urls.mjs` | wspólne moduły kontroli | danaco-official | tak |
| `prices.mjs`, `routes.mjs`, `cta.mjs`, `addresses.mjs`, `links.mjs`, `external-links.mjs`, `footer.mjs`, `placeholders.mjs`, `two-builds.mjs`, `html-valid.mjs` | kontrole warunków jakości budowy na zbudowanych wariantach | danaco-official | tak |
| `external-links-exceptions.json` | wyjątki sprawdzania odnośników zewnętrznych | danaco-official | tak |
| `build-checks.mjs` | uruchamia wszystkie kontrole jakości budowy | danaco-official | tak |
| `release-check.mjs`, `release/` | kontrola wersji z kodem wyjścia | danaco-official | tak |
| `media.mjs` | pliki mediów użyte na stronach: wpis w manifeście, limity rozmiaru mediów, sumy przy dostępnym katalogu mediów | danaco-official | tak |
| `tests/` | testy kontroli | danaco-official | tak |
| `language-exceptions.json` | wyjątki języka: nazwy własne i uznane trafienia, z uzasadnieniem | danaco-official | tak |
| `content-pages.mjs`, `feeds.mjs`, `search.mjs` | pokrycie stron treści, poprawność Atom i RSS, wyszukiwarka w Playwright | danaco-official | tak |
| `legal.mjs` | strony dokumentów prawnych zawierają wszystkie sekcje, wersję i datę; adres siedziby tylko na `/contact` i w dokumentach prawnych | danaco-official | tak |
| `form.mjs` | formularz `/contact` w Playwright z podstawionym API: 28 warunków (walidacja, 201, 422, 429, 403, 500, brak sieci, a11y) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
