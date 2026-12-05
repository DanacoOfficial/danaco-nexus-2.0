<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0034-nexus-new-tab-page.md -->
<!-- Responsibility:   Documents 0034-nexus-new-tab-page.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0034: Strona nowej karty Nexus

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Strony wewnętrzne pod `nexus://`” obejmuje własną stronę New Tab. Wymaganie PRD „Otwarcie nowej karty” wymaga pierwszego wyrenderowania nowej karty w czasie
poniżej 300 ms. Chromium wybiera stronę nowej karty w `search::NewTabURLDetails::ForProfile`:
`chrome://new-tab-page` (moduły WebUI, doodle, karty zdalne) przy wyszukiwarce Google, w innym przypadku
`chrome://new-tab-page-third-party` albo stronę nowej karty dostawcy wyszukiwania.

## Decyzja

- Własna strona `chrome://nexus-newtab` (Lit + Mojo, alias `nexus://newtab`). Zawiera znak Nexus One, pole
  wyszukiwania domyślnej wyszukiwarki profilu, kafelki najczęściej odwiedzanych stron (`history::TopSites`,
  dane lokalne) i skróty do Workspaces. Nie ma modułów zdalnych ani wywołań sieciowych przy otwarciu.
- Łatka zmienia wynik `NewTabURLDetails::ForProfile` dla profili zwykłych na `chrome://nexus-newtab`,
  niezależnie od wyszukiwarki. Profile incognito i gościa zachowują stronę Chromium.
- Zapytanie z pola wyszukiwania zamienia na adres proces przeglądarki: `TemplateURLService`, domyślna
  wyszukiwarka i `ReplaceSearchTerms`. Strona nie zna szablonów adresów.
- Budżet wymagania PRD „Otwarcie nowej karty” (poniżej 300 ms do pierwszego wyrenderowania) jest częścią testu przeglądarkowego strony (FCP od startu nawigacji).

## Konsekwencje

- Rozszerzenia z `chrome_url_overrides.newtab` nadal zastępują stronę, jak w Chromium.
- Ustawienie „Po otwarciu nowej karty” w ustawieniach Chromium dotyczy stron startowych, nie tej strony.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
