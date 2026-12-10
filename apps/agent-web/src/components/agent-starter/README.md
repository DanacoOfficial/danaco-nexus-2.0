<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/src/components/agent-starter/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-starter

## Cel
Ekran startowy pustej rozmowy z agentem: nagłówek „Co agent ma zrobić?”, opis działania agenta i trzy przykładowe zadania (`STARTER_TASKS`). Kliknięcie zadania wysyła jego treść jako polecenie.

## Właściwości
| Nazwa | Typ | Opis |
|---|---|---|
| `disabled` | `boolean` | blokuje przyciski zadań, gdy rozmowa się wczytuje albo przebieg trwa |
| `onPick` | `(text: string) => void` | wywoływane z treścią wybranego zadania |

## Klasy
`agent-starter`, `agent-starter-title`, `agent-starter-text`, `agent-starter-list`, `agent-starter-task`, `agent-starter-task-title`, `agent-starter-task-text`; wyłącznie zmienne `--nx-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
