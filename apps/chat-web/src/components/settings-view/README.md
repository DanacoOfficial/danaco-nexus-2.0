<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/src/components/settings-view/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# settings-view

Komponent `SettingsView` jest widokiem trasy `#/settings`. Wczytuje `GET /settings` i `GET /blocks`, pokazuje cztery przełączniki prywatności (potwierdzenia odczytu, status obecności, ostatnia aktywność, wiadomości tylko od kontaktów) i listę zablokowanych osób z przyciskiem „Odblokuj”. Każdy przełącznik zapisuje całe ustawienia przez `PUT /settings` od razu po zmianie. Błąd API widnieje pod nagłówkiem w obszarze `role="alert"`. Właściwości: `api`, `me`, `names`. Klasy: `settings-view-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
