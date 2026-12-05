<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/runbooks/design/build-and-test.md -->
<!-- Responsibility:   Documents build-and-test.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Design: budowa i testy

## Cel
Procedura budowy artefaktów systemu wyglądu i uruchomienia testów.

## Wymagania
- Node.js 26 (`>=26 <27`), pnpm 12;
- `pnpm install` w korzeniu repozytorium;
- do testów przeglądarkowych Playwright: `pnpm --filter @nexus/design-gallery exec playwright install chromium`.

## Budowa
```
deploy/design/build-artifacts.sh
```
Skrypt instaluje zależności z pliku blokady i buduje wszystkie pakiety `@nexus/design-*` w kolejności zależności. Wyniki trafiają do `dist/` każdego pakietu i nie są częścią repozytorium.

## Testy jednostkowe i przekrojowe
```
pnpm exec vitest run --config tools/design-config/vitest.config.ts --coverage
```
Obejmuje `packages/design-*/tests`, `apps/design-*/tests`, `tools/design-*/tests` i `tests/*/design`. Próg pokrycia: 90% wierszy, funkcji, gałęzi i instrukcji.

## Kontrola typów, stylu i reguł
```
pnpm -r --filter "@nexus/design-*" run typecheck
pnpm exec eslint --config tools/design-config/eslint.config.mjs apps packages tools tests
pnpm exec prettier --config tools/design-config/.prettierrc.json --ignore-path tools/design-config/.prettierignore --check apps packages tools tests
```

## Testy przeglądarkowe
```
pnpm --filter @nexus/design-gallery run test:e2e
pnpm --filter @nexus/design-gallery run test:visual
```
Wymagają zainstalowanej przeglądarki Chromium; serwery podglądu uruchamia konfiguracja Playwright na portach 4173 (galeria) i 4174 (dokumentacja).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
