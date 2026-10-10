#!/usr/bin/env bash
# Przenosi main z repositories/<element> do repositories/danaco-nexus-2.0/<element> (git subtree, pełna historia) i wypycha main
# repozytorium na GitHub DanacoGroup/danaco-nexus-2.0 — kopia kodu elementu poza serwerem.
# Użycie: wyslij-element.sh <element>
set -euo pipefail
E=$1
P=/danaco-nexus/danaco-projects/danaco-nexus-2.0
R=$P/repositories/danaco-nexus-2.0
G=(-c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl -c credential.helper= -c "credential.helper=!gh auth git-credential")
[ "$(git -C "$R" branch --show-current)" = main ] || { echo "repositories/danaco-nexus-2.0 nie jest na main"; exit 1; }
[ -z "$(git -C "$R" status --porcelain)" ] || { echo "repositories/danaco-nexus-2.0 ma niezapisane zmiany"; exit 1; }
git -C "$R" "${G[@]}" pull -q --ff-only origin main
if [ -d "$R/$E" ]; then
  git -C "$R" "${G[@]}" subtree pull -q --prefix="$E" "$P/repositories/$E" main -m "$E: stan z repositories/$E $(git -C "$P/repositories/$E" rev-parse --short main)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
else
  git -C "$R" "${G[@]}" subtree add -q --prefix="$E" "$P/repositories/$E" main -m "$E: kod elementu z historią (repositories/$E)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
fi
git -C "$R" "${G[@]}" push -q origin main
