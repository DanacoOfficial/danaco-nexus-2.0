<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0009-assistant-naming.md -->
<!-- Responsibility:   Documents 0009-assistant-naming.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0009: Nazwa „Nexus Copilot” — identyfikator techniczny `assistant`

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

„Copilot” jest zarejestrowanym znakiem towarowym Microsoft (między innymi dla usług AI i oprogramowania,
klasy 9 i 42) oraz używanym przez GitHub (Microsoft). Nexus One jest przeglądarką bezpośrednio konkurującą z
Microsoft Edge, w którym asystent nosi nazwę Copilot — ryzyko konfuzji w tej samej klasie produktów jest wysokie.

## Ocena ryzyka

| Czynnik | Ocena |
|---|---|
| Identyczność słowa w nazwie | wysoka |
| Ta sama kategoria produktu (przeglądarka + asystent AI) | wysoka |
| Siła znaku (znak rozpoznawalny) | wysoka |
| Łączne ryzyko sprzeciwu / roszczenia | **istotne** |

## Wynik decyzji

- W kodzie, API, bazach, identyfikatorach Mojo, nazwach pakietów i ścieżkach: `assistant`
  (`nexus-copilot` pozostaje tylko nazwą repozytorium ze zlecenia; pakiet npm `@nexus/assistant-service`,
  ścieżki API `/v1/assistant/…`, strona `nexus://assistant`).
- Nazwa wyświetlana pochodzi z jednego zasobu tłumaczeń (`IDS_NEXUS_ASSISTANT_NAME` w GRIT,
  `assistant.productName` w portalach) — zmiana nazwy marketingowej to zmiana dwóch napisów.
- Rekomendacja dla produktu: przed publicznym wydaniem przyjąć własną nazwę (badanie znaków EUIPO/USPTO).
  Do tego czasu nazwą wyświetlaną jest „Nexus Assistant”; „Nexus Copilot” nie jest używane w interfejsie.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
