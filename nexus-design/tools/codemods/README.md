<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# tools/codemods

## Cel

Skrypty migracji aplikacji Nexus na tokeny `@nexus/design-tokens`: zamiana nazw zmiennych CSS, przenumerowanie odstępów Nexus One i przejście z klasy `.dark` na atrybut `data-theme`.

## Kto korzysta

Zespoły aplikacji (Nexus AI, Nexus Mail, Nexus One) w krokach migracji; uruchomienie: `node tools/codemods/src/cli.ts <codemod> [--dry-run] [--declarations] <ścieżka>...`.

## Wykaz

| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/cli.ts`, `src/main.ts` | wiersz poleceń | danaco-official | tak |
| `src/codemods.ts` | rejestr codemodów (mapy z `@nexus/design-tokens/compat/*.json`) | danaco-official | tak |
| `src/rename-variables.ts` | zamiana zmiennych według mapy (`nexus-ai-vars`, `nexus-mail-vars`) | danaco-official | tak |
| `src/one-space.ts` | przenumerowanie odstępów Nexus One (`nexus-one-space`) | danaco-official | tak |
| `src/theme-class.ts` | `.dark` → `data-theme` (`theme-class`) | danaco-official | tak |
| `src/files.ts`, `src/types.ts` | przechodzenie po plikach, typy wspólne | danaco-official | tak |
| `tests/` | testy codemodów | danaco-official | tak |

## Sprzątanie

Codemody są jednorazowe na aplikację; po zakończeniu migracji wszystkich aplikacji katalog można usunąć.
