# @nexus/design-icons

## Cel
Jeden zestaw ikon interfejsu Nexusa: siatka 24 × 24, obszar rysunku 20 × 20 (margines 2), obrys 2 j., zakończenia i złącza zaokrąglone, kolor `currentColor`. Zestaw scala 95 ikon z biblioteki ikon Nexus AI, ikony zdefiniowane wprost w komponentach interfejsu Nexus AI (powłoka, komponenty, widok plików) oraz ikony z interfejsów Nexus One. Duplikaty (ta sama figura pod różnymi nazwami) zostały usunięte; dawne nazwy zapisano w polu `aliases` w `icons.json`.

## Kto korzysta
Wszystkie interfejsy Nexusa i witryna.

| Zastosowanie | Import |
|---|---|
| React 19 | `import { IconCheck, Icon } from "@nexus/design-icons/react"` (`<Icon name="check" />`, właściwości `size`, `title`) |
| Lit 3 | `import "@nexus/design-icons/lit"` i `<nx-icon name="check" size="20" label="Gotowe">` |
| Statyczny SVG | `@nexus/design-icons/svg/check.svg` |
| Sprite | `<use href="…/sprite.svg#nx-icon-check">` |
| Wykaz | `@nexus/design-icons/icons.json` (nazwa, kategoria, opis, pochodzenie, dawne nazwy) |

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `svg/*.svg` | źródło ikon, jedna ikona na plik | krok „@nexus/design-fonts, @nexus/design-icons”, dalej ręcznie | tak |
| `icons.json` | wykaz ikon z kategoriami, opisami i dawnymi nazwami | krok „@nexus/design-fonts, @nexus/design-icons”, dalej ręcznie | tak |
| `sprite.svg` | sprite generowany z `svg/` | `pnpm --filter @nexus/design-icons generate` | tak (zatwierdzony, test pilnuje zgodności) |
| `src/generated/` | dane ikon i komponenty React generowane z `svg/` | `pnpm --filter @nexus/design-icons generate` | tak (zatwierdzone, test pilnuje zgodności) |
| `src/generator/` | wczytanie wykazu, kontrola ikon, sprite, moduły generowane | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `src/react/`, `src/lit/` | komponenty React i element `nx-icon` | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `src/svg.ts`, `src/names.ts` | parser SVG i nazwy ikon | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `scripts/generate.ts` | polecenie generujące | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `tests/` | testy pakietu | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `dist/` | wynik budowy (`pnpm build`) | `tsc` | nie |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Nową ikonę dodaje się plikiem w `svg/` (obrys 2, siatka 24, `currentColor`, tylko elementy `path`, `circle`, `rect`, `line`, `polyline`, `polygon`, `ellipse`), wpisem w `icons.json` i poleceniem `generate`; test kontroluje spójność.
