<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/inbox-panel/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# inbox-panel

Komponent `InboxPanel` jest lewym panelem aplikacji. Pasek zawiera tytuł „Czat”, odnośnik do `#/settings` i przycisk „Nowa rozmowa”. Zakładki „Rozmowy” i „Archiwum” dzielą listę według pola `archived`. Stan `loading` pokazuje szkielet, stan `error` komunikat z przyciskiem „Spróbuj ponownie” (`onRetry`), a pusta lista stan pierwszego użycia z przyciskiem „Nowa rozmowa” (`onNew`). Na ekranie węższym niż 48rem pod listą pojawia się szeroki przycisk „Nowa rozmowa”. Właściwości: `items`, `state`, `activeId`, `me`, `names`, `onNew`, `onRetry`. Klasy: `inbox-panel-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
