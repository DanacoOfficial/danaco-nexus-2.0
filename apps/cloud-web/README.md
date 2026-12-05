<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/cloud-web/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# cloud-web

## Cel
Moduł interfejsu Nexus Cloud (React, Vite), osadzany w powłoce Nexus Home. Obecnie szkielet pakietu `@nexus/cloud-web` z kontrolą typów i testem prefiksu tras API; ekrany dostarcza osobny krok prac.

## Wymagania
Node.js 26.x i pnpm 12 (obszar roboczy pnpm w korzeniu repozytorium).

## Szybki start
```
pnpm install
```

## Budowa i testy
```
pnpm --filter @nexus/cloud-web typecheck
pnpm --filter @nexus/cloud-web test
```

## Zmienne środowiska
Brak.

## Układ
| Ścieżka | Rola |
|---|---|
| `src/` | kod interfejsu; `api-prefix.ts` trzyma prefiks tras API |
| `tests/` | testy jednostkowe vitest |
| `package.json`, `tsconfig.json` | pakiet `@nexus/cloud-web`, skrypty `typecheck` i `test` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
