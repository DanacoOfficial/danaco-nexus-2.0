#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/ci/check-commits.sh
# Responsibility:   Checks the commits of a revision range against the contribution rules.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

#
# Kontrola commitów zakresu rewizji według zasad wkładu:
#   - temat według Conventional Commits 1.0.0 z dozwolonym typem i zakresem,
#     najwyżej 72 znaki;
#   - treść ma wpis "Signed-off-by" autora commita (Developer Certificate of
#     Origin 1.1).
#
# Użycie: tools/ci/check-commits.sh <zakres-rewizji> | <początek> <koniec>
# Przykład: tools/ci/check-commits.sh origin/main..HEAD
#
# Środowisko:
#   NEXUS_COMMITS_ALLOW_FILE  wykaz opublikowanych już commitów zwolnionych z kontroli,
#                             bo ich historii się nie przepisuje (domyślnie
#                             tools/ci/commits-allow.txt). Każdy wiersz to pełny,
#                             40-znakowy identyfikator commita, opcjonalnie z komentarzem;
#                             wiersze od "#" i puste są pomijane.
#
# Dozwolone zakresy to nazwy katalogów w apps, services, packages, tools, deploy,
# tests/integration i tests/e2e oraz obszary repozytorium z AREAS poniżej.
#
# Kod wyjścia: 0 wszystkie commity poprawne, 1 błędne commity, 2 błąd użycia.

set -eu

readonly TYPES="feat|fix|perf|refactor|docs|test|build|ci|style|chore|revert"
readonly AREAS="workspace deps ci docs adr contracts tools release repo standard lint security"
readonly MAX_SUBJECT=72

case $# in
  1) range="$1" ;;
  2) range="$1..$2" ;;
  *)
    echo "Użycie: check-commits.sh <zakres-rewizji> | <początek> <koniec>" >&2
    exit 2
    ;;
esac

root=$(git rev-parse --show-toplevel)
cd "$root"

allow_file=${NEXUS_COMMITS_ALLOW_FILE:-tools/ci/commits-allow.txt}
allowed=" "
if [ -f "$allow_file" ]; then
  allowed=" $(sed -nE 's/^([0-9a-f]{40})([[:space:]].*)?$/\1/p' "$allow_file" | tr '\n' ' ')"
fi

scopes=" $AREAS "
for dir in apps/*/ services/*/ packages/*/ tools/*/ deploy/*/ tests/integration/*/ tests/e2e/*/; do
  [ -d "$dir" ] || continue
  scopes="$scopes$(basename "$dir") "
done

errors=0
fail() {
  errors=$((errors + 1))
  printf '%s: %s\n' "$1" "$2" >&2
}

commits=$(git rev-list --no-merges --reverse "$range")
for commit in $commits; do
  case "$allowed" in
    *" $commit "*) continue ;;
  esac
  short=$(git rev-parse --short "$commit")
  subject=$(git log -1 --format=%s "$commit")
  author_email=$(git log -1 --format=%ae "$commit")
  trailers=$(git log -1 --format='%(trailers:key=Signed-off-by,valueonly)' "$commit")

  if [ "${#subject}" -gt "$MAX_SUBJECT" ]; then
    fail "$short" "temat dłuższy niż $MAX_SUBJECT znaków"
  fi

  if printf '%s\n' "$subject" | grep -qE "^($TYPES)(\([a-z0-9-]+\))?!?: ([^ .]|[^ ].*[^.])$"; then
    scope=$(printf '%s\n' "$subject" | sed -nE 's/^[a-z]+\(([a-z0-9-]+)\).*/\1/p')
    if [ -n "$scope" ]; then
      case "$scopes" in
        *" $scope "*) ;;
        *) fail "$short" "nieznany zakres '$scope'" ;;
      esac
    fi
  else
    fail "$short" "temat nie ma postaci '<typ>(<zakres>): <opis>': $subject"
  fi

  if ! printf '%s\n' "$trailers" | grep -qF "<$author_email>"; then
    fail "$short" "brak wpisu 'Signed-off-by' autora <$author_email>"
  fi
done

if [ "$errors" -ne 0 ]; then
  echo "check-commits: błędów: $errors" >&2
  exit 1
fi
echo "check-commits: wszystkie commity zakresu $range są poprawne"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
