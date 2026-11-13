# tokens

## Cel
Źródła tokenów DTCG 2025. Wartość wizualna istnieje wyłącznie tutaj; pliki w `dist/` są wynikiem generatora.

## Kto korzysta
Generator `src/generator`, testy kontrastu i zgodności.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `base/color-neutral.json`, `base/color-primary.json`, `base/color-status.json` | skale kolorów (neutralna, akcentu, stanów) z wartościami OKLCH w `$extensions` | krok „@nexus/design-tokens” | tak |
| `base/typography.json` | kroje, grubości, rozmiary, interlinie, odstępy liter, style tekstu | krok „@nexus/design-tokens” | tak |
| `base/spacing.json`, `base/radius.json` | odstępy w siatce 4 px i ich role, promienie | krok „@nexus/design-tokens” | tak |
| `base/motion.json` | czasy, krzywe, odległości, sprężyna, opóźnienia, skale, kaskada, gesty | krok „@nexus/design-tokens” | tak |
| `base/effects.json`, `base/layout.json`, `base/z-index.json`, `base/icons.json` | krycie i rozmycie, układ i kontrolki, warstwy, ikony | krok „@nexus/design-tokens” | tak |
| `brand/aurora.json` | kolory znaku i gradienty Aurory | krok „@nexus/design-tokens” | tak |
| `themes/light.json`, `themes/dark.json`, `themes/amoled.json` | role semantyczne, elewacje i efekty każdego motywu | krok „@nexus/design-tokens” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
