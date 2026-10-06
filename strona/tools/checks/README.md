# nexus-website/tools/checks

## Cel
Kontrole bramki witryny uruchamiane poleceniem `pnpm run check:content`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | witryna.06 | tak |
| `shared.mjs` | wczytywanie treści i przeglądanie napisów | witryna.06 | tak |
| `data-schema.mjs` | walidacja `products.json` schematem | witryna.06 | tak |
| `registry.mjs` | spójność identyfikatorów, rodzajów i obszarów | witryna.06 | tak |
| `free-without-ai.mjs` | zakaz słów o AI poza elementami premium | witryna.06 | tak |
| `language.mjs` | LanguageTool pl-PL (adres z `LANGUAGETOOL_URL`) i reguły redakcji na treści | witryna.06 | tak |
| `language-exceptions.json` | wyjątki języka: nazwy własne i uznane trafienia, z uzasadnieniem | witryna.06 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
