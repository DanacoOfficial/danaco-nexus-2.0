#!/usr/bin/env bash
# Przenosi main z <element>/kod do repozytorium/<element> (git subtree, pełna historia) i wypycha main
# repozytorium na GitHub DanacoGroup/danaco-nexus-2.0 — kopia kodu elementu poza serwerem.
# Użycie: wyslij-element.sh <element>
set -euo pipefail
E=$1
P=/danaco-projects/danaco-nexus-2.0
R=$P/repozytorium
G=(-c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl -c credential.helper= -c "credential.helper=!gh auth git-credential")
[ "$(git -C "$R" branch --show-current)" = main ] || { echo "repozytorium/ nie jest na main"; exit 1; }
[ -z "$(git -C "$R" status --porcelain)" ] || { echo "repozytorium/ ma niezapisane zmiany"; exit 1; }
git -C "$R" "${G[@]}" pull -q --ff-only origin main
if [ -d "$R/$E" ]; then
  git -C "$R" "${G[@]}" subtree pull -q --prefix="$E" "$P/$E/kod" main -m "$E: stan z $E/kod $(git -C "$P/$E/kod" rev-parse --short main)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
else
  git -C "$R" "${G[@]}" subtree add -q --prefix="$E" "$P/$E/kod" main -m "$E: kod elementu z historią ($E/kod)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
fi
git -C "$R" "${G[@]}" push -q origin main
