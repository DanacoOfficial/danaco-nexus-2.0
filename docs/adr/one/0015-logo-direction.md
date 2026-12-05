<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0015-logo-direction.md -->
<!-- Responsibility:   Documents 0015-logo-direction.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0015: Wybór kierunku logo — monogram N na kafelku

- Status: zastąpiona przez ADR-0019
- Data: 2026-09-29

## Kontekst i problem

Opracowano cztery kierunki logo (`nexus-design-system/packages/brand/src/logo/directions/`), każdy w wersji jasnej
i ciemnej. Makieta porównawcza: `packages/brand/assets/mockups/logo-directions.png` (16, 32, 64, 128 px, favicon
w karcie, ikona w Docku/pasku zadań, tło jasne i ciemne).

| Kierunek | Opis | Uzasadnienie koncepcji |
|---|---|---|
| Monogram | geometryczne N na zaokrąglonym kafelku; przekątna jako „wiązka” iris — cyan | inicjał marki; przekątna łączy dwa filary — „nexus” jako połączenie |
| Węzeł | trzy połączone punkty w okręgu | sieć, synchronizacja urządzeń |
| Portal | pierścień przecięty skosem | wejście do sieci |
| Wstęga | wstęga złożona w N (dwie płaszczyzny) | ciągłość, jedna nić przez urządzenia |

## Ocena (skala 1–5, na podstawie makiety)

| Kryterium | Monogram | Węzeł | Portal | Wstęga |
|---|---|---|---|---|
| Rozpoznawalność w 16 px | 5 — N czytelne w obu motywach | 3 — linie zanikają, zostaje „trójkąt” | 4 | 2 — trzy pasy zlewają się |
| Czytelność w monochromii | 5 — kafelek z wyciętym N | 4 | 4 | 2 — złożenie znika bez drugiego odcienia |
| Unikalność wobec Edge, Chrome, Brave, Arc, Opera | 5 — żaden nie używa monogramu na kafelku | 2 — ikonografia „udostępnij/sieć” | 1 — pierścień jak Opera, skojarzenie ze znakiem zakazu | 4 |
| Skalowalność (16 px — 1024 px, siatka Apple) | 5 — kafelek pasuje do siatki macOS i kafelków Windows | 4 | 4 | 3 — brak kafelka, osobne tło w siatce |
| **Suma** | **20** | 13 | 13 | 11 |

## Wynik decyzji

Monogram. Warianty finalne: `symbol-light.svg`, `symbol-dark.svg`, `symbol-mono.svg` (kafelek z wyciętym N,
`currentColor`), `symbol-monochrome-glyph.svg` (samo N — ikony symboliczne). Wszystkie assety platform i sklepów
generuje `pnpm --filter @nexus/brand build` z tych czterech plików.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
