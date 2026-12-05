<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/integration/design/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Testy przekrojowe: design

## Cel
Testy sprawdzające granice między pakietami systemu wyglądu i kontraktami.

## Wymagania
Node.js 26, pnpm 12, zależności zainstalowane w korzeniu repozytorium.

## Zawartość
| Plik | Rola |
|---|---|
| `shell-contract.test.ts` | schemat `ShellContext` v1 (przykład i pliki wzorcowe), plik `extensions/premium.json` galerii, katalog problemów |
| `shell-guards.test.ts` | granice powłoki: brak tokenów, trasy z prefiksem aplikacji, brak zależności od agenta, teksty tylko w słowniku, rozmiar plików i funkcji |

## Uruchomienie
```
pnpm exec vitest run --config tools/design-config/vitest.config.ts tests/integration/design
```

## Zmienne środowiska
Brak.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
