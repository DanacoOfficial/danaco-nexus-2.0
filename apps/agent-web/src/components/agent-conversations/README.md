<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/src/components/agent-conversations/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-conversations

## Cel
Panel rozmów z agentem w lewej kolumnie: nagłówek „Agent” z przyciskiem „Nowa rozmowa”, lista rozmów od najnowszej (tytuł, oznaczenie „pracuje” przy trwającym przebiegu, czas ostatniej aktywności: godzina dla dzisiejszej, dzień dla starszej) i stan pusty z zachętą do pierwszego zadania. Bieżąca rozmowa ma `aria-current="page"`.

## Właściwości
| Nazwa | Typ | Opis |
|---|---|---|
| `conversations` | `Conversation[] \| null` | rozmowy z `GET /conversations`; `null` w trakcie wczytywania |
| `selectedId` | `string \| null` | otwarta rozmowa |
| `onNew` | `() => void` | utworzenie nowej rozmowy |

## Klasy
`agent-conversations`, `agent-conversations-toolbar`, `agent-conversations-heading`, `agent-conversations-list`, `agent-conversations-item`, `agent-conversations-title`, `agent-conversations-meta`, `agent-conversations-active`; wyłącznie zmienne `--nx-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
