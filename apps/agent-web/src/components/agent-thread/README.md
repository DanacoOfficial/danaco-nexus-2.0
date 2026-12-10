<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/src/components/agent-thread/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-thread

## Cel
Widok rozmowy z agentem. Nagłówek ma tytuł rozmowy, powrót do listy na wąskim ekranie i menu („Zmień nazwę”, „Usuń rozmowę” z potwierdzeniem). Pod nim jest historia wypowiedzi z przyciskiem „Wcześniejsze wiadomości” (kursor `before_id`). Trwająca odpowiedź agenta budowana jest ze strumienia SSE (`useRunStream`): tekst, aktywność narzędzi i stan (praca, błąd, zatrzymanie). Na dole stoi pole polecenia; w czasie pracy wysłanie dopisuje, a „Zatrzymaj” przerywa przebieg. Po zdarzeniu końcowym widok wczytuje historię z zapisaną odpowiedzią.

## Właściwości
| Nazwa | Typ | Opis |
|---|---|---|
| `api` | `AgentApi` | klient tras `/api/agent/v1` |
| `id` | `string` | identyfikator rozmowy |
| `onChanged` | `() => void` | zmiana listy rozmów (wysyłka, nowa nazwa, koniec przebiegu) |
| `onDeleted` | `() => void` | rozmowa usunięta |

## Klasy
`agent-thread`, `agent-thread-header`, `agent-thread-back`, `agent-thread-title`, `agent-thread-body`, `agent-thread-messages`, `agent-thread-status`, `agent-thread-error`; wyłącznie zmienne `--nx-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
