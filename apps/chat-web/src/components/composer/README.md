<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/composer/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# composer

Komponent `Composer` zbiera treść nowej wiadomości (do 4000 znaków z licznikiem). Enter wysyła, Shift+Enter dodaje nowy wiersz, a w trakcie składania znaków (IME) Enter nie wysyła. Każda zmiana treści zgłasza `onTyping(true)`, wysłanie albo wyczyszczenie pola `onTyping(false)`. Gdy `disabledReason` jest ustawione (prośba o rozmowę, grupa zamknięta), pole jest wyłączone, a powód stoi w miejscu podpowiedzi. Właściwości: `disabledReason`, `onSend`, `onTyping`. Klasy: `composer-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
