#!/usr/bin/env bash
# Scala stos PR (kolejne gałęzie na sobie) po kolei: przestawia bazę na main przed scaleniem poprzedniego,
# scala aktualny main do gałęzi, uruchamia bramkę i scala PR przy zielonej. Gałęzie usuwa na końcu.
# Użycie: scal-stos.sh <repozytorium GitHub> <drzewo robocze> <id do logów> <PR1> [<PR2> ...]
set -uo pipefail
R=$1; W=$2; ID=$3; shift 3
B=/danaco-projects/nexus-home/build
G=(-c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl -c credential.helper= -c "credential.helper=!gh auth git-credential")
GALEZIE=()
for PR in "$@"; do gh pr edit "$PR" -R "$R" --base main >/dev/null 2>&1; done
N=0
for PR in "$@"; do
  N=$((N + 1))
  BR=$(gh pr view "$PR" -R "$R" --json headRefName --jq .headRefName)
  GALEZIE+=("$BR")
  git -C "$W" "${G[@]}" fetch -q origin
  git -C "$W" checkout -q "$BR" && git -C "$W" reset -q --hard "origin/$BR"
  if ! git -C "$W" "${G[@]}" merge -q --no-edit origin/main >/dev/null 2>&1; then
    echo "$BR: konflikt z main: $(git -C "$W" diff --name-only --diff-filter=U | tr '\n' ' ')"
    git -C "$W" merge --abort
    exit 1
  fi
  if ! "$B/tools/bramka-kroku.sh" "$W" "$ID-$N" > "$TMPDIR/stos-$ID-$N.txt" 2>&1; then
    echo "$BR: bramka CZERWONA"; cat "$TMPDIR/stos-$ID-$N.txt"; exit 1
  fi
  git -C "$W" "${G[@]}" push -q origin "HEAD:$BR"
  sleep 10
  gh pr merge "$PR" -R "$R" --squash >/dev/null || { echo "$BR: scalenie PR #$PR nieudane"; exit 1; }
  echo "$BR: zielona, scalony #$PR"
done
for BR in "${GALEZIE[@]}"; do git -C "$W" "${G[@]}" push -q origin --delete "$BR" 2>/dev/null; done
