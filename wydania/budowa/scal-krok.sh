#!/usr/bin/env bash
# Scala gałąź kroku do main w <element>/kod (repozytorium wewnętrzne, bez zdalnego) po zielonej bramce,
# przenosi stan elementu do repozytorium/<element> (git subtree) i wypycha go na GitHub.
# Użycie: scal-krok.sh <element> <krok> [<katalog składnika w kod/, np. konta>]
set -uo pipefail
E=$1; K=$2; S=${3:-.}
P=/danaco-projects/danaco-nexus-2.0
B=$P/materialy/budowa
KOD=$P/$E/kod
D=$B/drzewa/$K
G=(-c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl -c credential.helper= -c "credential.helper=!gh auth git-credential")
[ -d "$D" ] || { echo "brak drzewa $D"; exit 2; }
[ -z "$(git -C "$D" status --porcelain)" ] || { echo "$K: niezapisane zmiany w drzewie"; exit 1; }
if ! git -C "$D" "${G[@]}" merge -q --no-edit main >/dev/null 2>&1; then
  echo "$K: konflikt z main: $(git -C "$D" diff --name-only --diff-filter=U | tr '\n' ' ')"
  git -C "$D" merge --abort; exit 1
fi
"$P/repozytorium/wydania/budowa/bramka-kroku.sh" "$D/$S" "$K" || { echo "$K: bramka CZERWONA"; exit 1; }
[ -z "$(git -C "$KOD" status --porcelain)" ] || { echo "$E/kod: niezapisane zmiany na main"; exit 1; }
git -C "$KOD" "${G[@]}" merge -q --squash "krok/$K" && git -C "$KOD" "${G[@]}" commit -q -m "$K: $(git -C "$D" log -1 --format=%s)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" || { echo "$K: scalenie do main nieudane"; exit 1; }
git -C "$KOD" worktree remove "$D" && git -C "$KOD" branch -q -D "krok/$K"
"$P/repozytorium/wydania/budowa/wyslij-element.sh" "$E" || exit 1
echo "$K: zielona, scalony do $E/kod ($(git -C "$KOD" rev-parse --short HEAD)), repozytorium/$E wypchnięte"
