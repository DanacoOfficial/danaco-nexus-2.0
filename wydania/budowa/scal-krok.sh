#!/usr/bin/env bash
# Scala gałąź kroku do main w <element>/kod (repozytorium wewnętrzne, bez zdalnego) po zielonej bramce,
# przenosi stan elementu do repozytorium/<element> (git subtree) i wypycha go na GitHub.
# Użycie: scal-krok.sh <element> <krok>
# Bramka obejmuje całą aplikację: każdą część z pola `parts` w kod/nexus-release.toml albo korzeń kod/.
set -uo pipefail
E=$1; K=$2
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
CZESCI=$(python3 -c 'import sys, tomllib; print(" ".join(tomllib.load(open(sys.argv[1], "rb")).get("parts", [])))' "$D/nexus-release.toml" 2>/dev/null)
for C in ${CZESCI:-.}; do
  ID=$K; [ "$C" = . ] || ID="$K-$C"
  "$P/repozytorium/wydania/budowa/bramka-kroku.sh" "$D/$C" "$ID" || { echo "$K: bramka CZERWONA ($C)"; exit 1; }
done
[ -z "$(git -C "$KOD" status --porcelain)" ] || { echo "$E/kod: niezapisane zmiany na main"; exit 1; }
# tytuł z ostatniego commitu pracy, nie z automatycznego zapisu zabezpieczającego (zabezpiecz_prace.py)
TYTUL=$(git -C "$D" log --no-merges --format=%s main..HEAD | grep -v -m 1 '^Zapis zabezpieczający')
if ! git -C "$KOD" "${G[@]}" merge -q --squash "krok/$K"; then
  echo "$K: scalenie do main nieudane"; git -C "$KOD" reset -q --merge; exit 1
fi
if ! git -C "$KOD" "${G[@]}" commit -q -m "$K: ${TYTUL:-scalenie kroku}

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"; then
  echo "$K: commit scalenia nieudany"; git -C "$KOD" reset -q --merge; exit 1
fi
git -C "$KOD" worktree remove "$D" && git -C "$KOD" branch -q -D "krok/$K"
"$P/repozytorium/wydania/budowa/wyslij-element.sh" "$E" || exit 1
# po scaleniu zbędne są zielone przebiegi bramki, postęp i notatka kroku; przebiegi czerwone zostają
# w dzienniki/<krok>/<czas>/ jako ślad (np. niestabilnych testów)
for P in "$B/dzienniki/$K"/*/ "$B/dzienniki/$K"-*/*/; do
  [ -f "$P/gate.txt" ] && grep -q '^Wynik: ZIELONA' "$P/gate.txt" && rm -rf "$P"
done
for D in "$B/dzienniki/$K" "$B/dzienniki/$K"-*; do
  [ -d "$D" ] || continue
  rm -f "$D/gate.txt" "$D/gate.json"
  rmdir "$D" 2>/dev/null || true
done
rm -f "$B/postep/$K.md" "$B/ustalenia/$K.md"
echo "$K: zielona, scalony do $E/kod ($(git -C "$KOD" rev-parse --short HEAD)), repozytorium/$E wypchnięte"
