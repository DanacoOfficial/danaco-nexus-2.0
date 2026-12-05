<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0044-malicious-site-protection.md -->
<!-- Responsibility:   Documents 0044-malicious-site-protection.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0044: Ochrona przed złośliwymi stronami — otwarte listy Nexus z opcjonalnym Google Safe Browsing

- Status: przyjęta
- Data: 2026-09-30
- Uzupełnia: ADR-0010

## Kontekst

ADR-0010 wyłącza domyślnie zapytania do Google, w tym Safe Browsing. Bez zamiennika przeglądarka nie ostrzega
przed phishingiem i złośliwym oprogramowaniem.

## Decyzja (właściciel, 2026-09-30)

- Domyślnie: lista blokad dystrybuowana przez serwer Nexus One, budowana z otwartych źródeł (URLhaus,
  OpenPhish Community, PhishTank) z zachowaniem ich licencji; przeglądarka sprawdza adresy lokalnie, żaden
  adres strony nie opuszcza urządzenia.
- Użytkownik może w ustawieniach włączyć dodatkowo Google Safe Browsing (świadoma zgoda, opis skutków
  dla prywatności).

## Konsekwencje

- Serwer aktualizacji albo osobne zadanie pobiera i scala listy, publikuje je w formacie lokalnej bazy
  `components/safe_browsing`; przeglądarka odświeża listę okresowo.
- Wykrywalność niższa niż Google Safe Browsing w trybie domyślnym — kompromis na rzecz prywatności.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
