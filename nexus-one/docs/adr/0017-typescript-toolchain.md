<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# ADR-0017: Narzędzia TypeScript — TypeScript 6.0, Node.js 24+, pnpm, Vitest

- Status: przyjęta
- Data: 2026-09-29

## Kontekst

Na 29.09.2026 najnowszy TypeScript to 7.0.2 (kompilator natywny), ale `typescript-eslint` 8.71 obsługuje
TypeScript `>=4.8.4 <6.1.0`. ESLint z regułami typowanymi jest wymagany (standard kodu, rozdział zlecenia o standardzie kodu).

## Wynik decyzji

| Narzędzie | Wersja | Uzasadnienie |
|---|---|---|
| TypeScript | `~6.0` | najnowsza wersja wspierana przez typescript-eslint; przejście na 7.x po wsparciu |
| Node.js | ≥ 24 (host: 26.8) | `node file.ts` uruchamia TypeScript bez kompilacji (usuwanie typów) — skrypty budowy bez dodatkowych narzędzi |
| pnpm | 12 | workspace'y, deterministyczny lockfile |
| Vitest | 5 | testy i pokrycie v8 z progami 95% |
| Prettier / ESLint | 3.9 / 10 | formatowanie i lint (`typescript-eslint` strict) |

Na hoście deweloperskim magazyn pnpm konta: `PNPM_CONFIG_STORE_DIR=/danaco-nexus/danaco-cache/konta/admin/pnpm-store`
(wspólny magazyn `/danaco-nexus/danaco-programs/zasoby/pnpm/store` jest tylko do odczytu dla konta).
