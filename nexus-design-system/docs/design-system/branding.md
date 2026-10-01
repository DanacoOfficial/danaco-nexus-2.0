# Branding

Decyzja o znaku: `docs/adr/0046-logo-satellite-laguna.md` (repozytorium obszaru roboczego; zastępuje znak z ADR-0019).
Znak Nexus One należy do rodziny znaku Danaco Nexus (`/danaco/nexus/repozytorium/marka/logo/LOGO_CONCEPTS.md`);
kopia wzorca: `packages/brand/src/logo/reference/danaco-nexus-symbol.svg`.

## Konstrukcja

Siatka 96 j., kafel 84 j. (`viewBox="0 0 84 84"`), współrzędne w pliku = siatka minus 6.

| Element   | Wartość                                                                                               | Wspólne z Danaco Nexus                  |
| --------- | ----------------------------------------------------------------------------------------------------- | --------------------------------------- |
| Kafel     | superelipsa n = 4,6, 192 punkty                                                                       | tak                                     |
| Gradient  | Laguna 135°: `#16DDAB` 0%, `#12A4C9` 40%, `#1761FF` 75%, `#5932FF` 100%; blask biel 30% → 0%          | nie — Aurora tylko w znaku macierzystym |
| Pierścień | „o”: środek (42; 42), oś R 19, grubość 12 (R 25 / R 13) jak łuk rodziny, zakończenia półkoliste r 6   | konstrukcja tak, litera nie             |
| Punkt     | r 6,5 jak w znaku macierzystym, na osi pierścienia pod kątem 45° (godz. 1:30), w przerwie pierścienia | tak                                     |
| Odstępy   | zakończenie–punkt 3,5 j. po obu stronach                                                              | —                                       |

Znaczenie: „o” z „one” jako orbita — przeglądarka i przestrzeń użytkownika; punkt Nexusa (AI) krąży w jej
przerwie jak satelita. Rodzinę niosą kafel, grubość linii, zakończenia i punkt; produkt wyróżniają litera i gradient.

## Warianty

| Plik                          | Użycie                                                                           |
| ----------------------------- | -------------------------------------------------------------------------------- |
| `symbol.svg`                  | sygnet pełnobarwny; kafel nie zależy od motywu                                   |
| `symbol-16.svg`               | rysunek na siatce 16 px (n = 3,6, kreski 2 px) — rastry do 24 px włącznie        |
| `symbol-mono.svg`             | druk jednobarwny, grawer; kafel z wyciętym glifem, kolor z `currentColor`        |
| `symbol-monochrome-glyph.svg` | ikony symboliczne (pasek systemowy Linux, szablony macOS)                        |
| `lockup-light/dark.svg`       | logo poziome: sygnet + „nexus one” (Figtree: „nexus” Bold 700, „one” Medium 500) |

Napis jak w rodzinie (Nexus Mail): „nexus” w barwie tekstu, nazwa produktu w barwie drugorzędnej — tło jasne
`#1D1B22` / `#787B87` na `#F9FAFE`, tło ciemne `#F9FAFE` / `#9A9EA9` na `#0D0F17`; światło −25/1000 em, małe litery.

## Reguły

Obowiązują zakazy znaku Danaco Nexus (LOGO_CONCEPTS.md, rozdz. 10), w szczególności:

- kafel wyłącznie jako superelipsa n = 4,6, prosto, gradient Laguna 135° w kolejności mięta → cyjan → błękit → iris;
- bez obrysu, cienia (poza systemowym cieniem ikony macOS), fazy i efektów 3D; grubość pierścienia 12 j.;
- na gradiencie lub zdjęciu wyłącznie biały glif bez kafla (`symbol-monochrome-glyph.svg` z bielą);
- w 16 px wyłącznie `symbol-16.svg`, nigdy zmniejszony sygnet wzorcowy;
- napis małymi literami, Figtree Bold („nexus”) + Medium (produkt); nie odwracać wag ani barw.

Pole ochronne: ¼ szerokości sygnetu. Minimalny rozmiar: sygnet 16 px (ekran), 6 mm (druk); logo poziome 96 px.
Nazwa produktu: „Nexus One”; asystent: nazwa z zasobu tłumaczeń (ADR-0009).

## Generowanie

`pnpm --filter @nexus/brand build`: `generate-logo.ts` liczy geometrię (`src/logo-geometry.ts`) i zapisuje
`src/logo/final` oraz `src/logo/directions`; `generate-assets.ts` tworzy favicon (ICO, PNG 16–512, SVG), ikony Windows
(ICO), macOS (ICNS wg siatki Apple 824/1024), Linux (hicolor PNG + SVG + symbolic + `.desktop`), ekrany powitalne,
banery, assety Microsoft Store, Mac App Store, Flathub, Snap; `render-directions.ts` — makietę kierunków ze wzorcem.
Plików SVG w `src/logo` nie edytuje się ręcznie.
