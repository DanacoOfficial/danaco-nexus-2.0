#!/usr/bin/env bash
# Scala gałąź kroku do main w repositories/<element> (repozytorium wewnętrzne, bez zdalnego) po zielonej kontroli jakości,
# przenosi stan elementu do repositories/danaco-nexus-2.0/<element> (git subtree) i wypycha go na GitHub.
# Użycie: scal-krok.sh <element> <krok>
# Kontrola jakości obejmuje całą aplikację: każdą część z pola `parts` w nexus-release.toml repozytorium elementu albo jego korzeń.
set -uo pipefail
E=$1; K=$2
P=/danaco-nexus/danaco-projects/danaco-nexus-2.0
B=$P/build/workspace
KOD=$P/repositories/$E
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
  "$P/repositories/danaco-nexus-2.0/wydania/budowa/kontrola-kroku.sh" "$D/$C" "$ID" || { echo "$K: kontrola jakości CZERWONA ($C)"; exit 1; }
done
[ -z "$(git -C "$KOD" status --porcelain)" ] || { echo "repositories/$E: niezapisane zmiany na main"; exit 1; }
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
"$P/repositories/danaco-nexus-2.0/wydania/budowa/wyslij-element.sh" "$E" || exit 1
# po scaleniu zbędne są zielone przebiegi kontroli jakości, postęp i notatka kroku; przebiegi czerwone zostają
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
echo "$K: zielona, scalony do repositories/$E ($(git -C "$KOD" rev-parse --short HEAD)), repositories/danaco-nexus-2.0/$E wypchnięte"
