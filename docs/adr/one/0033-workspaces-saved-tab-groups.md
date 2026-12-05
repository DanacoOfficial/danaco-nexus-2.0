<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0033-workspaces-saved-tab-groups.md -->
<!-- Responsibility:   Documents 0033-workspaces-saved-tab-groups.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0033: Workspaces na zapisanych grupach kart Chromium

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Wymaganie PRD „Workspaces” obejmuje grupy kart i sesje zapisywane, odtwarzane i synchronizowane, a wymaganie PRD „Strony wewnętrzne pod `nexus://`” — strony
`nexus://workspaces`. Chromium 154 ma na desktopie zapisane grupy kart (`TabGroupSyncService`). Każda grupa
kart jest zapisywana z tytułem, kolorem i kartami, a po zamknięciu można ją odtworzyć. Zapisane grupy
synchronizuje typ danych `SAVED_TAB_GROUP`, który serwer Sync Nexus Account obsługuje jak każdy inny typ
(przechowywanie encji niezależne od typu, ADR-0022).

## Decyzja

- Workspace to zapisana grupa kart Chromium. Nexus nie wprowadza własnego modelu danych ani typu
  synchronizacji: zapis, odtwarzanie, synchronizację i rozwiązywanie konfliktów zapewnia kod Chromium.
- Strona `chrome://nexus-workspaces` (alias `nexus://workspaces`, ADR-0029; Lit + Mojo) pokazuje wszystkie
  zapisane grupy profilu (tytuł, kolor, karty, stan „otwarty”) i pozwala:
  - otworzyć workspace w bieżącym oknie (`OpenTabGroup`), a gdy jest już otwarty, przejść do niego,
  - usunąć workspace (`RemoveGroup`),
  - zapisać karty bieżącego okna jako nowy workspace (`AddToNewGroup` i tytuł). Pomijane są karty przypięte
    (nie mogą należeć do grupy) i karty z innych grup.
- Strona obserwuje `TabGroupSyncService` i odświeża listę po zmianach lokalnych i z synchronizacji.
- Łatka `0007-nexus-workspaces-webui.patch` rejestruje stronę (konfiguracja WebUI, binder Mojo, zasoby).
  Kod strony jest w `nexus/browser/ui/webui/workspaces` i `nexus/browser/resources/workspaces`.

## Konsekwencje

- Workspaces są dostępne także z natywnego interfejsu grup kart Chromium (pasek zakładek, menu). Strona
  Nexus jest ich widokiem, nie osobnym magazynem.
- Pełna „sesja” jako wiele okien w jednym workspace nie jest częścią tej decyzji. Workspace odpowiada jednej
  grupie kart. Wielookienkowe sesje odtwarza istniejący mechanizm przywracania sesji Chromium.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
