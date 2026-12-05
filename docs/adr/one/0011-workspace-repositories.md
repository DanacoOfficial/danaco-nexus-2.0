<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0011-workspace-repositories.md -->
<!-- Responsibility:   Documents 0011-workspace-repositories.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0011: Obszar roboczy — niezależne repozytoria git obok repozytorium przekrojowego

- Status: zastąpiona przez ADR-0052
- Data: 2026-09-29

## Wynik decyzji

`nexus-one1/` jest repozytorium dokumentacji przekrojowej (research, architektura, ADR, bezpieczeństwo,
wydajność, pliki stanu pracy). Sześć repozytoriów komponentów to osobne repozytoria git w podkatalogach,
wykluczone w `.gitignore` obszaru.

| Kryterium | Osobne repozytoria (wykluczone) | Submoduły | Monorepo |
|---|---|---|---|
| Zgodność ze zleceniem („własne `git init`” per repozytorium) | tak | tak | nie |
| Koszt commitu fazy | jeden commit w repozytorium | + commit wskaźnika w nadrzędnym | jeden |
| Niezależne wersjonowanie i wydania (release-please) | tak | tak | wymaga konfiguracji wielu pakietów |

Wersje aplikacji przypina zamek ekosystemu (rozstrzygnięcie „Wydanie całej aplikacji” w dokumentacji projektu).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
