<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/src/components/tool-activity/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tool-activity

## Cel
Lista narzędzi użytych przez agenta w trwającej odpowiedzi: ikona stanu, nazwa narzędzia, stan słownie (`w toku`, `gotowe`, `błąd`, `przerwane`) i podsumowanie wyniku ze zdarzenia `tool.finished`. Pusta lista nie tworzy elementu.

## Właściwości
| Nazwa | Typ | Opis |
|---|---|---|
| `tools` | `ToolActivity[]` (`state/live-turn.ts`) | wywołania narzędzi w kolejności rozpoczęcia |

## Klasy
`tool-activity`, `tool-activity-item` (atrybut `data-status`), `tool-activity-icon`, `tool-activity-name`, `tool-activity-status`, `tool-activity-summary`; wyłącznie zmienne `--nx-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
