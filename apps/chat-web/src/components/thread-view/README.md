<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/thread-view/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# thread-view

Komponent `ThreadView` jest widokiem trasy `#/c/<id>`. Składa `ThreadHeader`, `RequestBanner` (tylko w stanie `request`), `MessageList`, `Composer`, `ThreadDialogs` i, dla grup, `MembersSheet`.

Dane pochodzą z hooków `useThread` (historia `GET /conversations/{id}/messages`, zdarzenia brokera tej rozmowy), `useTyping` (ramki `typing`) i `useConversationActions` (wyciszenie, archiwum, zmiana nazwy, wyjście, blokada, zgłoszenie, decyzja o prośbie). Hook `useMarkRead` wysyła `POST /conversations/{id}/read` z najwyższym `seq` wątku, gdy karta przeglądarki jest widoczna, i przekazuje wynik do `onRead`.

Podtytuł nagłówka pokazuje kolejno: osoby piszące, zamkniętą grupę, prośbę o rozmowę, liczbę członków grupy albo „Rozmowa bezpośrednia”. Pole wiadomości jest zablokowane w zamkniętej grupie i do czasu akceptacji prośby. Właściwości: `api`, `conversation`, `me`, `names`, `onConversation`, `onRemoved`, `onRead`, `onPeople`. Klasy: `thread-view-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
