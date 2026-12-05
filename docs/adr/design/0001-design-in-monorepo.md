<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/design/0001-design-in-monorepo.md -->
<!-- Responsibility:   Documents 0001-design-in-monorepo.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR 0001: system wyglądu jako zestaw pakietów w monorepozytorium

## Status
Przyjęta.

## Kontekst
System wyglądu był osobnym katalogiem z własnym obszarem roboczym pnpm. Jego pakiety używają co najmniej dwie aplikacje, więc wchodzą do `packages/`; dokumentacja i galeria są aplikacjami; narzędzia migracji są narzędziem deweloperskim.

## Decyzja
- pakiety: `packages/design-<nazwa>` (npm `@nexus/design-<nazwa>`);
- aplikacje: `apps/design-docs`, `apps/design-gallery`;
- narzędzia: `tools/design-codemods`, `tools/design-config`;
- kontrakty: `contracts/schemas/design/`, `contracts/fixtures/design/`;
- testy przekrojowe: `tests/integration/design/`.

## Konsekwencje
- wspólna konfiguracja (TypeScript, ESLint, Prettier, Vitest) leży w `tools/design-config/` i jest wskazywana jawnie poleceniem (`--config`);
- przeniesione pliki zachowują historię (`git mv`);
- kopie kontraktów powłoki w `contracts/` zdublowały kontrakt prowadzony osobno; źródłem prawdy ma być jeden zestaw schematów.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
