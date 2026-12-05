<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0010-start-without-data-migration.md -->
<!-- Responsibility:   Documents 0010-start-without-data-migration.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Start bez migracji danych z Nexusa 1.0

| Pole | Wartość |
|---|---|
| Temat | start Nexus 2.0 bez migracji obecnych klientów i danych |
| Warstwa | fundament |
| Podstawa | decyzja właściciela 07.10.2026; `docs/architecture/overview.md`; plan wykonawczy `overview` (poza repozytorium), rozdział „Obecny system i start bez migracji” |
| Data | 2026-10-07 |

Poprzednie rozwiązanie tego tematu (migracja obecnych klientów i danych w trzech oknach przełączenia: tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna; skrypty `nexus-migracje`, punkty cofnięcia) przestało obowiązywać: Nexus 2.0 jest samodzielny i startuje bez migracji danych z Nexusa 1.0.

## 1. Decyzja

Nexus 2.0 zaczyna z pustymi danymi. Klienci zakładają konta w 2.0 w Nexus Home, wybierają plan i konfigurują usługi od początku. Nexus 1.0 działa niezależnie i nie jest ani źródłem, ani celem żadnego kroku planu 2.0.

## 2. Skutki

| Obszar | Skutek |
|---|---|
| Tożsamość | konta powstają przez rejestrację w 2.0; hasła, sesje i klucze urządzeń z 1.0 nie są przenoszone |
| Płatności | subskrypcje, salda kredytów i dane Stripe zaczynają się od zera w 2.0 |
| Poczta, kalendarze, kontakty | skrzynki i dane powstają w 2.0 od początku |
| Chmura, rozmowy, wiedza, strony | przestrzenie 2.0 są puste; nic nie jest kopiowane z Nexusa 1.0 |
| Plan wykonawczy | trzy okna przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroki migracji, punkty bez powrotu i punkty cofnięcia migracji nie wchodzą do harmonogramu |
| Komunikacja do klientów | brak komunikatów o oknach przełączenia; klienci 2.0 dostają zwykłe komunikaty o rejestracji i planach |

## 3. Źródła informacyjne

Wiedza odczytana z Nexusa 1.0 (stan danych, układ aplikacji, kod) służy wyłącznie jako materiał informacyjny. Fragmenty pozostałych dokumentów, które opisują migrację z Nexusa 1.0, nie są zależnością żadnego kroku.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
