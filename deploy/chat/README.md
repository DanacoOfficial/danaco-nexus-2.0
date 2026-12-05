<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           deploy/chat/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# deploy/chat

## Cel
Opis budowy elementów Nexus Chat niezależny od serwera: usługa `services/chat-api` i aplikacja `apps/chat-web`. Przepisy wdrożenia konkretnego serwera (jednostki, strony HTTP, wskaźniki wydań) nie należą do repozytorium.

## Budowa usługi
```
uv build --package nexus-chat-api --out-dir dist/chat-api
```
Wynikiem jest pakiet wheel `nexus_chat_api` z poleceniem `nexus-chat-api`. Procesy usługi: jeden proces z dwoma nasłuchami (port API i port wewnętrzny); konfiguracja ze zmiennych środowiska opisanych w `services/chat-api/README.md`. Usługa nie ma migracji bazy.

## Budowa aplikacji web
```
pnpm install --frozen-lockfile
pnpm --filter @nexus/chat-web build
```
Wynikiem jest katalog `apps/chat-web/dist/` ze statycznymi plikami; wymaga przekierowania `/api/chat/v1` (także WebSocket) do usługi.

## Kontrola stanu
- `GET /health/live` i `GET /health/ready` na porcie API;
- `GET /metrics` (format Prometheus) na porcie wewnętrznym.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
