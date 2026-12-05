<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0046-logo-satellite-laguna.md -->
<!-- Responsibility:   Documents 0046-logo-satellite-laguna.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0046: Znak Nexus One — „satelita” na gradiencie Laguna

- Status: przyjęta
- Data: 2026-10-01
- Zastępuje: znak „arch-one” i gradient Aurora z ADR-0019 (zasady rodziny z ADR-0019 obowiązują)

## Kontekst

Znak „arch-one” (ADR-0019) powtarzał łuk „n” i gradient Aurora znaku Danaco Nexus. Właściciel uznał go za kopię
znaku macierzystego: produkty Nexus mają mieć wspólną koncepcję i fundament znaku, ale nie 1:1 ten sam znak.
Wymagania: inny gradient tła, glif w tej samej konstrukcji, ale z litery „o”, oryginalny i nieszablonowy.

## Rozważone kierunki

Dziewięć szkiców „o” na gradientach Laguna i Borealis (wszystkie: kafel n = 4,6, linia 12 j., zakończenia r 6):

| Kierunek | Ocena |
|---|---|
| satelita — „o” z przerwą, punkt rodziny w przerwie | wybrany: czytelne „o”, punkt Nexusa, dobry w 16 px |
| dwa łuki | odrzucony: czyta się jak ikona synchronizacji |
| rozwinięcie (spirala z punktu) | odrzucony: czyta się jak „6” / „b” |
| wyjście (ogon z pierścienia) | odrzucony: czyta się jak „σ” |
| okno (pierścień-superelipsa) | odrzucony: przycisk „stop” |
| podkowa z punktem | odrzucony: pinezka mapy |
| drzwi (przerwa u góry, punkt w środku) | odrzucony: przycisk zasilania |

## Decyzja (właściciel, 2026-10-01)

- Glif „satelita”: pierścień „o” na osi R 19 (krawędzie R 25 / R 13 jak łuk rodziny), przerwa na 45° (godzin 1:30),
  punkt r 6,5 na osi w przerwie, odstęp 3,5 j. Rysunek 16 px osobny (punkt odsunięty, odstęp 1,4 px).
- Gradient **Laguna** (przyciemniony na prośbę właściciela): `#16DDAB` — `#12A4C9` — `#1761FF` — `#5932FF`, 135°,
  ten sam blask co w rodzinie. Iris na końcu wiąże go z Aurorą.
- Napis jak w Nexus Mail: „**nexus**” Bold w barwie tekstu + „one” Medium w barwie drugorzędnej.
- Źródło: `nexus-design-system/packages/brand/src/logo-geometry.ts` (`satellitePath`, `LAGUNA_STOPS`); assety
  generuje `pnpm --filter @nexus/brand build`.

## Konsekwencje

- Wszystkie assety marki (favicon, ikony Windows/macOS/Linux, ekrany powitalne, banery, sklepy) wygenerowane
  z nowego znaku; ikony przeglądarki (`nexus-one-browser`, BRANDING) do odświeżenia przy kolejnej budowie.
- Strona nowej karty i rama okna przechodzą na znak i barwy Laguna w projekcie okna.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
