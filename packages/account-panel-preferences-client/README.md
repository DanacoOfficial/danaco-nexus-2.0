<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# account-panel-preferences-client

## Cel
Klient TypeScript preferencji użytkownika udostępnianych przez `services/account-panel-api` (`@nexus/preferences-client`). Używany przez panel konta i aplikacje, które odczytują preferencje.

## Wymagania
Node.js 26, pnpm 12.

## Szybki start
```sh
pnpm --dir packages/account-panel-preferences-client run build
```

## Testy
```sh
pnpm --dir packages/account-panel-preferences-client run test
```

## Zmienne środowiska
Pakiet nie czyta zmiennych środowiska; adres usługi przekazuje wywołujący.
