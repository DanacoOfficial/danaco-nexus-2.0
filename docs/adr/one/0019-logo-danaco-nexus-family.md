<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0019-logo-danaco-nexus-family.md -->
<!-- Responsibility:   Documents 0019-logo-danaco-nexus-family.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0019: Znak Nexus One w rodzinie znaku Danaco Nexus — łuk z jedynką

- Status: przyjęta; zastępuje ADR-0015
- Data: 2026-09-29

## Kontekst i problem

Właściciel polecił (2026-09-29) opracować nowy logotyp Nexus One spójny z tożsamością znaku Danaco Nexus
(koncepcje logo i normatywny generator geometrii w katalogu marki repozytorium Nexusa 1.0).
Monogram N z ADR-0015 (fiolet, zaokrąglony prostokąt, krój Inter) nie ma z nim wspólnego elementu.

Tożsamość Danaco Nexus: kafel-superelipsa n = 4,6 (84 j. w siatce 96), gradient Aurora 135° (Apricot `#FF8A5B` —
Rose `#F2528F` — Iris `#7B5CFF` — Sky `#3BA7FF`) z blaskiem, biały łuk o grubości 12 j. czytany jako „n”, punkt
r 6,5 j. w środku okręgu łuku, logotyp Figtree małymi literami (Medium + Bold). Zakazy znaku (rozdział „Zakazy — tak i nie” w `znak.mdx`)
obowiązują także znak produktu.

## Czynniki decyzji

1. Spójność z rodziną Danaco Nexus — wspólne elementy konstrukcji, nie tylko barwy.
2. Odrębność od znaku macierzystego widoczna w 32 px (znak produktu nie może być mylony z marką parasolową).
3. Rozpoznawalność w 16 px, czytelność w monochromii, unikalność wobec Edge / Chrome / Brave / Arc / Opera,
   skalowalność (kryteria zlecenia, F3 pkt 1).

## Rozważone kierunki

Wszystkie cztery korzystają z kafla, gradientu, grubości 12 j. i półkolistych zakończeń znaku macierzystego;
generuje je `nexus-design-system/packages/brand/src/logo-geometry.ts`. Makieta (16/32/64/128 px, karta, Dock,
tło jasne i ciemne, pierwszy wiersz — wzorzec Danaco Nexus): `packages/brand/assets/mockups/logo-directions.png`.

| Kierunek   | Glif                                                                           |
| ---------- | ------------------------------------------------------------------------------ |
| `arch-one` | łuk Danaco Nexus bez zmian; punkt wydłużony w pionową „jedynkę” do linii stóp  |
| `tab`      | łuk jako karta przeglądarki stojąca na poziomym pasku; punkt w środku łuku      |
| `orbit`    | łuk domknięty w pierścień R 19 wokół punktu                                    |
| `monogram` | wersalik N z trzech kresek o grubości 12 j.                                    |

## Ocena (1–5, na podstawie makiety)

| Kryterium                              | arch-one | tab | orbit | monogram |
| -------------------------------------- | -------- | --- | ----- | -------- |
| Spójność z Danaco Nexus                | 5 — ten sam łuk, punkt przekształcony | 4 | 3 — łuk zamieniony w pierścień | 2 — obce słownictwo kształtów, brak łuku i punktu |
| Odrębność od znaku macierzystego w 32 px | 4 — kreska zamiast punktu wyraźna | 5 | 5 | 5 |
| Rozpoznawalność w 16 px                | 4 — z rysunkiem `symbol-16.svg` | 3 — pasek dominuje, sylwetka „dzwonu” | 5 | 5 |
| Monochromia                            | 5 — wycięcie jedną ścieżką evenodd | 5 | 5 | 3 — kontury nakładają się, brak wersji z wycięciem |
| Unikalność wobec przeglądarek          | 5 | 4 | 1 — pierścień jak Opera | 4 |
| Skalowalność                           | 5 | 4 | 5 | 5 |
| **Suma**                               | **28** | 25 | 24 | 24 |

## Wynik decyzji

`arch-one`. Łuk jest identyczny z łukiem Danaco Nexus (test `logo-geometry.test.ts` porównuje kontur i kafel
ze wzorcem), a punkt — „Twoja AI” — wydłuża się w jedynkę: n + 1 = nexus one. Górne zakończenie jedynki leży
w środku okręgu łuku, więc zachowana jest zasada konstrukcji „cyrklem” znaku macierzystego. Odstęp jedynki od
łuku wynosi 7 j. w każdym kierunku.

Konsekwencje wykonawcze:

- jeden sygnet pełnobarwny `symbol.svg` (kafel nie zależy od motywu, jak w Danaco Nexus); motyw zmienia wyłącznie
  barwy napisu w `lockup-light/dark.svg`;
- osobny rysunek 16 px `symbol-16.svg` (kafel n = 3,6, kreski i odstępy 2 px) dla rastrów do 24 px — zgodnie
  z zakazem zmniejszania sygnetu wzorcowego do 16 px;
- logotyp Figtree: „nexus” Medium 500 w barwie marki parasolowej, „one” Bold 700; statyczne instancje kroju
  w `packages/brand/fonts` (resvg nie obsługuje osi wagi kroju zmiennego), licencja OFL 1.1;
- barwy `#fde7ef` / `#2a1f5c` w metainfo Flathub.

## Konsekwencje

- Pozytywne: marka produktu czytelnie należy do rodziny Danaco Nexus; geometria liczona, nie rysowana ręcznie.
- Negatywne: w 16 px trzy pionowe kreski mogą być odczytane jako „m”; łagodzi to łuk domknięty nad środkową
  kreską i odstęp 2 px w rysunku 16 px.
- Assety platform i ikony nakładki przeglądarki trzeba generować ponownie przy każdej zmianie geometrii
  (`pnpm --filter @nexus/brand build`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
