<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/connection-banner/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# connection-banner

Komponent `ConnectionBanner` pokazuje pasek stanu połączenia z brokerem `/ws`, gdy połączenie nie jest otwarte. Element `role="status"` zostaje w drzewie także przy działającym połączeniu, aby czytnik ekranu ogłosił zmianę.

| Stan (`LiveStatus`) | Komunikat |
|---|---|
| `open` | brak paska |
| kod zamknięcia 4403 | „Konto ma zablokowany dostęp do czatu. Skontaktuj się z pomocą Nexus.” |
| kod zamknięcia 4401 | „Sesja wygasła. Zaloguj się ponownie.” |
| `connecting` | „Łączenie z czatem…” |
| `closed` | „Brak połączenia z czatem. Nowe wiadomości pojawią się po ponownym połączeniu.” |

Komunikat zwraca funkcja `connectionMessage(status)` z modułu `src/connection-status.ts`. Klasy: `connection-banner`, `connection-banner[data-visible]`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
