#!/usr/bin/env bash
# Scala stos PR (kolejne gałęzie na sobie) po kolei: przestawia bazy na main, każdą kolejną gałąź
# przenosi (rebase) na aktualny main bez commitów poprzedniej, uruchamia bramkę i scala PR przy zielonej.
# Gałęzie usuwa na końcu.
# Użycie: scal-stos.sh <repozytorium GitHub> <drzewo robocze> <id do logów> <PR1> [<PR2> ...]
set -uo pipefail
R=$1; W=$2; ID=$3; shift 3
B=/danaco-projects/nexus-home/build
G=(-c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl -c credential.helper= -c "credential.helper=!gh auth git-credential")
GALEZIE=()
POPRZEDNI=""
for PR in "$@"; do gh pr edit "$PR" -R "$R" --base main >/dev/null 2>&1; done
N=0
for PR in "$@"; do
  N=$((N + 1))
  BR=$(gh pr view "$PR" -R "$R" --json headRefName --jq .headRefName)
  GALEZIE+=("$BR")
  git -C "$W" "${G[@]}" fetch -q origin
  git -C "$W" checkout -q -B "$BR" "origin/$BR"
  ORYGINAL=$(git -C "$W" rev-parse HEAD)
  if [ -n "$POPRZEDNI" ]; then
    if ! git -C "$W" "${G[@]}" rebase -q --onto origin/main "$POPRZEDNI" >/dev/null 2>&1; then
      echo "$BR: konflikt przy przenoszeniu na main: $(git -C "$W" diff --name-only --diff-filter=U | tr '\n' ' ')"
      git -C "$W" rebase --abort; exit 1
    fi
  elif ! git -C "$W" "${G[@]}" merge -q --no-edit origin/main >/dev/null 2>&1; then
    echo "$BR: konflikt z main: $(git -C "$W" diff --name-only --diff-filter=U | tr '\n' ' ')"
    git -C "$W" merge --abort; exit 1
  fi
  POPRZEDNI=$ORYGINAL
  # BRAMKA_POLECENIE: inne sprawdzenie dla repozytoriów bez nexus-release.toml (np. pełne testy nexus-platform)
  if ! ( if [ -n "${BRAMKA_POLECENIE:-}" ]; then cd "$W" && bash -c "$BRAMKA_POLECENIE"; else "$B/tools/bramka-kroku.sh" "$W" "$ID-$N"; fi ) > "$TMPDIR/stos-$ID-$N.txt" 2>&1; then
    echo "$BR: bramka CZERWONA"; cat "$TMPDIR/stos-$ID-$N.txt"; exit 1
  fi
  git -C "$W" "${G[@]}" push -q --force-with-lease origin "HEAD:$BR"
  sleep 10
  gh pr merge "$PR" -R "$R" --squash >/dev/null || { echo "$BR: scalenie PR #$PR nieudane"; exit 1; }
  echo "$BR: zielona, scalony #$PR"
done
for BR in "${GALEZIE[@]}"; do git -C "$W" "${G[@]}" push -q origin --delete "$BR" 2>/dev/null; done
