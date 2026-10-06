# tools/codemods

## Cel

Skrypty migracji aplikacji Nexus na tokeny `@nexus/design-tokens`: zamiana nazw zmiennych CSS, przenumerowanie odstępów Nexus One i przejście z klasy `.dark` na atrybut `data-theme`.

## Kto korzysta

Zespoły aplikacji (Nexus AI, Nexus Mail, Nexus One) w krokach migracji; uruchomienie: `node tools/codemods/src/cli.ts <codemod> [--dry-run] [--declarations] <ścieżka>...`.

## Wykaz

| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/cli.ts`, `src/main.ts` | wiersz poleceń | ręcznie | tak |
| `src/codemods.ts` | rejestr codemodów (mapy z `@nexus/design-tokens/compat/*.json`) | ręcznie | tak |
| `src/rename-variables.ts` | zamiana zmiennych według mapy (`nexus-ai-vars`, `nexus-mail-vars`) | ręcznie | tak |
| `src/one-space.ts` | przenumerowanie odstępów Nexus One (`nexus-one-space`) | ręcznie | tak |
| `src/theme-class.ts` | `.dark` → `data-theme` (`theme-class`) | ręcznie | tak |
| `src/files.ts`, `src/types.ts` | przechodzenie po plikach, typy wspólne | ręcznie | tak |
| `tests/` | testy codemodów | ręcznie | tak |

## Sprzątanie

Codemody są jednorazowe na aplikację; po zakończeniu migracji wszystkich aplikacji katalog można usunąć.
