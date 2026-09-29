# Branding

Decyzja o znaku: `docs/adr/0019-logo-danaco-nexus-family.md` (repozytorium obszaru roboczego; zastępuje ADR-0015).
Znak Nexus One należy do rodziny znaku Danaco Nexus (`/danaco/nexus/repozytorium/marka/logo/LOGO_CONCEPTS.md`);
kopia wzorca: `packages/brand/src/logo/reference/danaco-nexus-symbol.svg`.

## Konstrukcja

Siatka 96 j., kafel 84 j. (`viewBox="0 0 84 84"`), współrzędne w pliku = siatka minus 6.

| Element  | Wartość                                                                                      | Wspólne z Danaco Nexus |
| -------- | -------------------------------------------------------------------------------------------- | ---------------------- |
| Kafel    | superelipsa n = 4,6, 192 punkty                                                              | tak                    |
| Gradient | Aurora 135°: `#FF8A5B` 0%, `#F2528F` 38%, `#7B5CFF` 72%, `#3BA7FF` 100%; blask biel 30% → 0% | tak                    |
| Łuk      | środek (42; 41), oś R 19, grubość 12 (R 25 / R 13), nogi 17–29 i 55–67, stopy y 63, r 6      | tak                    |
| Jedynka  | kreska 36–48 × 41–63 z półkolistymi zakończeniami r 6; górne zakończenie w środku łuku       | nie — zastępuje punkt  |
| Odstępy  | jedynka–łuk 7 j. w każdym kierunku                                                           | —                      |

Znaczenie: łuk Danaco Nexus („n”, przestrzeń użytkownika) z punktem wydłużonym w „1” — n + 1 = nexus one.
Górne zakończenie jedynki leży w środku okręgu łuku, tam gdzie punkt w znaku macierzystym.

## Warianty

| Plik                          | Użycie                                                                           |
| ----------------------------- | -------------------------------------------------------------------------------- |
| `symbol.svg`                  | sygnet pełnobarwny; kafel nie zależy od motywu                                   |
| `symbol-16.svg`               | rysunek na siatce 16 px (n = 3,6, kreski 2 px) — rastry do 24 px włącznie        |
| `symbol-mono.svg`             | druk jednobarwny, grawer; kafel z wyciętym glifem, kolor z `currentColor`        |
| `symbol-monochrome-glyph.svg` | ikony symboliczne (pasek systemowy Linux, szablony macOS)                        |
| `lockup-light/dark.svg`       | logo poziome: sygnet + „nexus one” (Figtree: „nexus” Medium 500, „one” Bold 700) |

Barwy napisu jak w logotypie Danaco Nexus: tło jasne `#787B87` / `#1D1B22` na `#F9FAFE`, tło ciemne `#9A9EA9` / `#F9FAFE`
na `#0D0F17`; światło −25/1000 em, małe litery.

## Reguły

Obowiązują zakazy znaku Danaco Nexus (LOGO_CONCEPTS.md, rozdz. 10), w szczególności:

- kafel wyłącznie jako superelipsa n = 4,6, prosto, gradient 135° w kolejności Apricot → Rose → Iris → Sky;
- bez obrysu, cienia (poza systemowym cieniem ikony macOS), fazy i efektów 3D; grubość łuku i jedynki 12 j.;
- na gradiencie Aurora lub zdjęciu wyłącznie biały glif bez kafla (`symbol-monochrome-glyph.svg` z bielą);
- w 16 px wyłącznie `symbol-16.svg`, nigdy zmniejszony sygnet wzorcowy;
- napis małymi literami, Figtree Medium + Bold; nie odwracać wag ani barw.

Pole ochronne: ¼ szerokości sygnetu. Minimalny rozmiar: sygnet 16 px (ekran), 6 mm (druk); logo poziome 96 px.
Nazwa produktu: „Nexus One”; asystent: nazwa z zasobu tłumaczeń (ADR-0009).

## Generowanie

`pnpm --filter @nexus/brand build`: `generate-logo.ts` liczy geometrię (`src/logo-geometry.ts`) i zapisuje
`src/logo/final` oraz `src/logo/directions`; `generate-assets.ts` tworzy favicon (ICO, PNG 16–512, SVG), ikony Windows
(ICO), macOS (ICNS wg siatki Apple 824/1024), Linux (hicolor PNG + SVG + symbolic + `.desktop`), ekrany powitalne,
banery, assety Microsoft Store, Mac App Store, Flathub, Snap; `render-directions.ts` — makietę kierunków ze wzorcem.
Plików SVG w `src/logo` nie edytuje się ręcznie.
