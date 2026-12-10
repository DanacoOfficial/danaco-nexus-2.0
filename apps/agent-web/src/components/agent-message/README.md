<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/src/components/agent-message/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-message

## Cel
Jedna wypowiedź w rozmowie z agentem: polecenie użytkownika (po prawej, tło akcentu) albo odpowiedź agenta (po lewej, powierzchnia z obramowaniem). Akapity oddziela pusty wiersz, tekst zachowuje podziały wierszy. Pod tekstem może stać dodatkowa treść (`footer`), na przykład aktywność narzędzi trwającej odpowiedzi.

## Właściwości
| Nazwa | Typ | Opis |
|---|---|---|
| `role` | `"user" \| "assistant"` | autor wypowiedzi |
| `text` | `string` | treść |
| `createdAt` | `string` (ISO) | czas wypowiedzi; brak oznacza odpowiedź w toku |
| `footer` | `ReactNode` | treść pod tekstem |

## Klasy
`agent-message` (atrybut `data-role`), `agent-message-bubble`, `agent-message-paragraph`, `agent-message-time`; wyłącznie zmienne `--nx-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
