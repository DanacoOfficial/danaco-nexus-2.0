<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/account-panel-web/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# account-panel-web

## Cel
Panel konta Nexus Home (React, Vite): profil, bezpieczeństwo, powiadomienia i preferencje. Deklaruje się w rejestrze aplikacji przez `app.manifest.json` i `extensions/premium.json`; komunikuje się z `services/account-panel-api`.

## Wymagania
Node.js 26, pnpm 12; zależności instaluje `pnpm install` w korzeniu repozytorium. Klient preferencji: `packages/account-panel-preferences-client`.

## Szybki start
```sh
pnpm --dir apps/account-panel-web run build
pnpm --dir apps/account-panel-web run typecheck
```

## Testy
```sh
pnpm --dir apps/account-panel-web run test       # vitest
bash tools/run-tests.sh tests/integration/home   # zgodność deklaracji z kontraktami
```

## Zmienne środowiska
Aplikacja nie czyta zmiennych środowiska w czasie działania.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
