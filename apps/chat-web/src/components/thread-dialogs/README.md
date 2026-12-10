<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/thread-dialogs/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# thread-dialogs

Komponent `ThreadDialogs` skupia okna widoku rozmowy. Właściwość `dialog` (typ `ThreadDialog`) wybiera jedno okno:

| `dialog.kind` | Okno | Działanie po potwierdzeniu |
|---|---|---|
| `rename` | `TextDialog`, nazwa grupy do 100 znaków | `actions.rename` (`PATCH /conversations/{id}`) |
| `edit` | `TextDialog` wielowierszowy, do 4000 znaków | `onEdit(message.id, text)` (`PATCH /messages/{id}`) |
| `report` | `ReportDialog`; z `message` zgłasza tę wiadomość, bez niej całą rozmowę | `actions.report` (`POST /reports`) |
| `leave` | `Dialog` niszczący: ukrycie rozmowy, wyjście z grupy albo zamknięcie grupy przez właściciela | `actions.leave` |
| `block` | `Dialog` niszczący | `actions.block` (`POST /blocks`, potem ukrycie rozmowy) |

Komponent nie ma własnych stylów; wygląd pochodzi z okien `@nexus/design-react` i komponentów `text-dialog` oraz `report-dialog`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
