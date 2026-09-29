# Branding

Decyzja o kierunku: `docs/adr/0015-logo-direction.md` (repozytorium obszaru roboczego).

## Warianty

| Plik                          | Użycie                                                               |
| ----------------------------- | -------------------------------------------------------------------- |
| `symbol-light.svg`            | domyślny sygnet: ikony aplikacji, favicon, tła jasne                 |
| `symbol-dark.svg`             | tła ciemne (splash ciemny, materiały na ciemnym tle)                 |
| `symbol-mono.svg`             | druk jednobarwny, grawer, ikony systemowe z kolorem z `currentColor` |
| `symbol-monochrome-glyph.svg` | ikony symboliczne (pasek systemowy Linux, szablony macOS)            |
| `lockup-*.svg`                | logo poziome: sygnet + „Nexus One” (Inter 600)                       |

## Reguły

- Pole ochronne: ¼ szerokości sygnetu z każdej strony.
- Minimalny rozmiar: sygnet 16 px (ekran), 6 mm (druk); logo poziome 96 px szerokości.
- Zakazy: obracanie, zmiana proporcji, zmiana kolorów gradientu, cień inny niż systemowy (siatka macOS), obrys, umieszczanie
  na tle o kontraście < 3:1 z kafelkiem.
- Nazwa produktu: „Nexus One”; asystent: nazwa z zasobu tłumaczeń (ADR-0009), obecnie „Nexus Assistant”.

## Generowanie assetów

`pnpm --filter @nexus/brand build` tworzy z czterech plików źródłowych: favicon (ICO, PNG 16–512, SVG), ikony Windows (ICO),
macOS (ICNS wg siatki Apple 824/1024), Linux (hicolor PNG + SVG + symbolic + `.desktop`), ekrany powitalne, banery,
assety Microsoft Store, Mac App Store, Flathub (metainfo), Snap.
