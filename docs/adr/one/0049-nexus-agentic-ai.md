<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0049-nexus-agentic-ai.md -->
<!-- Responsibility:   Documents 0049-nexus-agentic-ai.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0049: Nexus jako agentowa AI — także w Nexus One

- Status: przyjęta
- Data: 2026-10-01
- Uzupełnia: ADR-0042 (asystent = agent Nexusa), `docs/architecture/one/extended-features.md`

## Decyzja (właściciel, 2026-10-01)

Nexus — w Danaco Nexus i w przeglądarce Nexus One — pełni rolę agentowej AI: wykonuje zadania za użytkownika
(planuje, używa narzędzi, działa na stronach i plikach, raportuje wynik), a nie tylko odpowiada w rozmowie.

## Konsekwencje dla Nexus One

- Asystent w przeglądarce to interfejs agenta Nexusa (przebiegi `runs` z narzędziami i zdarzeniami SSE, etap Nexusa „Dostawca OIDC i API Nexusa”),
  rozszerzony o narzędzia przeglądarki: odczyt i działanie na stronie (wypełnianie pól, klikanie, przewijanie,
  wyszukiwanie), karty i workspace'y, pobieranie plików, automatyzacje uruchamiane na żądanie
  (framework `chrome/browser/actor` Chromium 154 po stronie przeglądarki).
- Każda czynność agenta widoczna w panelu (dziennik kroków), z możliwością przerwania; potwierdzenie
  użytkownika przed płatnością, wysłaniem danych osobowych, pobraniem i uruchomieniem programu, instalacją;
  agent nie ma dostępu do haseł ani danych płatniczych. Szczegóły w ADR przed wdrożeniem narzędzi (faza funkcji rozszerzonych).
- Wejścia do agenta: pole „Zapytaj Nexus” na nowej karcie, panel asystenta, menu kontekstowe, pasek przy
  zaznaczeniu, polecenia głosowe (po wyborze usługi mowy bez Google, ADR-0010).
- Kontrakt z Nexusem dostaje etap narzędzi przeglądarki: agent Nexusa wywołuje narzędzia wykonywane lokalnie
  w przeglądarce użytkownika (do uzgodnienia z zespołem Nexusa po etapie „Dostawca OIDC i API Nexusa”).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
