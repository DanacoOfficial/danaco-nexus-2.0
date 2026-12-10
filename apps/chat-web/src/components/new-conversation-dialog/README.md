<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/new-conversation-dialog/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# new-conversation-dialog

Komponent `NewConversationDialog` zakłada rozmowę: zakładka Rozmowa (jedna osoba, `POST /conversations` z `kind=direct`; istniejąca rozmowa z tą osobą zostaje otwarta) albo Grupa (nazwa do 120 znaków i członkowie, `kind=group`). Osoby dodaje `AddressField` po dokładnym adresie konta. Bez osób okno pokazuje „Dodaj co najmniej jedną osobę.”, grupa bez nazwy „Podaj nazwę grupy.”, a błąd API (blokada, limit 50 członków, `contacts_only`) — komunikat problemu. Właściwości: `api`, `open`, `onCreated`, `onClose`. Klasy: `new-conversation-dialog-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
