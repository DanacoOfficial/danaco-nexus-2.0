<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/message-list/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# message-list

Komponent `MessageList` pokazuje wątek: przycisk „Wczytaj starsze wiadomości” (gdy serwer ma starsze), podział na dni, wiadomości `MessageItem` i wiadomości wysyłane z tego urządzenia `PendingItem`. Po każdej nowej wiadomości przewija do końca. Oznaczenie „Przeczytano” dostaje ostatnia własna wiadomość, gdy `readSeq` (najwyższy kursor odczytu innych kont) ją obejmuje. Region ma `aria-live="polite"`, więc czytnik ekranu ogłasza nowe wiadomości. Właściwości: `messages`, `pending`, `hasOlder`, `me`, `group`, `names`, `readSeq`, `onLoadOlder`, `onRetry`, `onDiscard`, `onEdit`, `onDelete`, `onReport`. Klasy: `message-list-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
