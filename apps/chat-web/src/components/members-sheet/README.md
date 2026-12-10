<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/members-sheet/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# members-sheet

Komponent `MembersSheet` (panel `Sheet`) pokazuje członków grupy z rolą (właściciel grupy, administrator, członek, zaproszenie). Właściciel nadaje i odbiera rolę administratora oraz przekazuje grupę; właściciel i administrator usuwają członków i dodają nowych po adresie (`AddressField`). Po każdej zmianie lista jest wczytywana ponownie, a błąd API (na przykład limit 50 członków) zostaje pod listą. Właściwości: `api`, `open`, `conversation`, `me`, `names`, `onPeople`, `onClose`. Klasy: `members-sheet-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
