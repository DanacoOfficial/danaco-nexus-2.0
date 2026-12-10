<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/ci/README.md -->
<!-- Responsibility:   Documents the full check of a branch and the workflow ci.yml. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/ci

## Cel
Pełna kontrola gałęzi przed scaleniem do `main` (`docs/adr/0011-repository-and-release-pipeline.md`, rozdział 5.2). Te same kontrole biegną lokalnie (`full-check.sh`) i na GitHubie (`.github/workflows/ci.yml`, wyłącznie `workflow_dispatch`, raz na czubku gałęzi).

## Kto korzysta
Osoba scalająca gałąź, agenci budowy Nexus 2.0, właściciel.

## Użycie
```sh
tools/ci/full-check.sh --out "$TMPDIR/full-check-<gałąź>"   # wszystkie kroki; podsumowanie w summary.txt
tools/ci/full-check.sh --list                                # nazwy kroków
tools/ci/full-check.sh --only lint,typecheck --allow-dirty   # wybrane kroki na drzewie ze zmianami
tools/ci/check-commits.sh origin/main..HEAD                  # tematy i Signed-off-by commitów gałęzi
gh workflow run ci.yml --ref <gałąź>                         # przebieg na runnerach GitHuba
```

Gałąź trafia do `main`, gdy `summary.txt` nie ma `FAIL`; każdy `SKIP` (brak narzędzia, nazwanego w podsumowaniu) akceptuje osoba scalająca albo instaluje narzędzie i powtarza krok.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `full-check.sh` | pełna kontrola gałęzi: 18 kroków, dziennik każdego kroku, `summary.txt`, `exit-code.txt`; kod 0, gdy żaden krok nie zawiódł | danaco-official | tak |
| `check-commits.sh` | Conventional Commits 1.0.0 z zakresem = katalog składnika albo obszar repozytorium, temat do 72 znaków, `Signed-off-by` autora | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Dzienniki pełnej kontroli powstają poza repozytorium (`--out`, domyślnie `$TMPDIR/nexus-full-check-<commit>-<czas>`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
