<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/account-panel-login/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# account-panel-login

## Cel
Ekran logowania i rejestracji konta Nexus Home (React, Vite). Aplikacja statyczna; komunikuje się z usługą `services/account-panel-api` przez trasy opisane w `contracts/schemas/account-panel/openapi.json`.

## Wymagania
Node.js 26, pnpm 12; zależności instaluje `pnpm install` w korzeniu repozytorium.

## Szybki start
```sh
pnpm --dir apps/account-panel-login run build      # budowa do dist/
pnpm --dir apps/account-panel-login run typecheck  # kontrola typów
```

## Testy
```sh
pnpm --dir apps/account-panel-login run test       # vitest
```

## Zmienne środowiska
Aplikacja nie czyta zmiennych środowiska w czasie działania; adres usługi wynika z trasy względnej.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
