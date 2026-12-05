<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/design-codemods/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/design-codemods

## Cel

Skrypty migracji aplikacji Nexus na tokeny `@nexus/design-tokens`: zamiana nazw zmiennych CSS, przenumerowanie odstępów Nexus One i przejście z klasy `.dark` na atrybut `data-theme`.

## Kto korzysta

Zespoły aplikacji (Nexus AI, Nexus Mail, Nexus One) w krokach migracji; uruchomienie: `node tools/design-codemods/src/cli.ts <codemod> [--dry-run] [--declarations] <ścieżka>...`.

## Wykaz

| Plik/katalog | Rola |
|---|---|
| `src/cli.ts`, `src/main.ts` | wiersz poleceń |
| `src/codemods.ts` | rejestr codemodów (mapy z `@nexus/design-tokens/compat/*.json`) |
| `src/rename-variables.ts` | zamiana zmiennych według mapy (`nexus-ai-vars`, `nexus-mail-vars`) |
| `src/one-space.ts` | przenumerowanie odstępów Nexus One (`nexus-one-space`) |
| `src/theme-class.ts` | `.dark` → `data-theme` (`theme-class`) |
| `src/files.ts`, `src/types.ts` | przechodzenie po plikach, typy wspólne |
| `tests/` | testy codemodów |

## Sprzątanie

Codemody są jednorazowe na aplikację; po zakończeniu migracji wszystkich aplikacji katalog można usunąć.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-codemods run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
