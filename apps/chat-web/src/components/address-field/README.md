<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/address-field/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# address-field

Komponent `AddressField` dodaje osoby po dokładnym adresie konta Nexus (przycisk Dodaj albo Enter). Adres trafia do `GET /api/chat/v1/users/lookup?address=`; brak konta daje komunikat „Nie ma konta Nexus o tym adresie.”, inne błędy — komunikat problemu API. Wybrane osoby są etykietami z przyciskiem usunięcia. W trybie `single` (rozmowa bezpośrednia) nowa osoba zastępuje poprzednią. Wyszukiwania częściowego nie ma (decyzja architektury czatu). Właściwości: `api`, `label`, `single`, `people`, `onChange`. Klasy: `address-field-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
