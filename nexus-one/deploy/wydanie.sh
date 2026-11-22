#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Buduje niezmienne wydanie serwera Sync Nexus One (apps/sync-server, ADR-0042) i ustawia je na etapie.
# Użycie: deploy/wydanie.sh <przedsionek|produkcja> [katalog repozytorium Nexus One]
# Wydanie: /danaco-nexus/danaco-projects/danaco-nexus-2.0/releases/nexus-one/sync/wydania/<RRRRMMDD-GGMMSS-commit>, etap: dowiązanie
# /danaco-nexus/danaco-projects/danaco-nexus-2.0/releases/nexus-one/sync/<etap> (jednostka danaco-nexus-2-nexus-one-sync-<etap>
# czyta kod z dowiązania, nie z repozytorium).
set -euo pipefail
etap="${1:?Podaj etap: przedsionek albo produkcja}"
[[ "${etap}" == przedsionek || "${etap}" == produkcja ]] || { echo "Nieznany etap: ${etap}" >&2; exit 1; }
repo="${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
root="${NEXUS_ONE_WYDANIA:-/danaco-nexus/danaco-projects/danaco-nexus-2.0/releases/nexus-one}/sync"
[[ -z "$(git -C "${repo}" status --porcelain -- apps/sync-server)" ]] || {
  echo "Niezatwierdzone zmiany w ${repo}/apps/sync-server — wydanie powstaje wyłącznie z zatwierdzonego kodu" >&2
  exit 1
}
znacznik="$(date -u +%Y%m%d-%H%M%S)-$(git -C "${repo}" rev-parse --short HEAD)"
cel="${root}/wydania/${znacznik}"
robocze="$(mktemp -d)"
trap '/usr/bin/rm -rf "${robocze}"' EXIT

# Budowa z czystego klonu zatwierdzonego kodu: wydanie nie zależy od drzewa roboczego, a `pnpm deploy`
# (który przycina zależności) nie narusza node_modules repozytorium deweloperskiego.
git clone --quiet --no-hardlinks "${repo}" "${robocze}/repozytorium"
zrodla="${robocze}/repozytorium"
pnpm --dir "${zrodla}" install --frozen-lockfile --filter @nexus/one-sync-server...
pnpm --dir "${zrodla}" --filter @nexus/one-sync-server build
# `--legacy`: tryb zgodny z dotychczasowym układem `pnpm deploy` (bez wstrzykiwania pakietów obszaru).
pnpm --dir "${zrodla}" --filter @nexus/one-sync-server deploy --legacy --prod "${robocze}/sync"
# `pnpm deploy` pomija katalogi ignorowane przez git: skompilowany kod (dist) dokładany jawnie.
cp -a "${zrodla}/apps/sync-server/dist" "${robocze}/sync/dist"
for wymagany in dist/main.js drizzle/meta/_journal.json; do
  [[ -f "${robocze}/sync/${wymagany}" ]] || { echo "Wydanie bez ${wymagany}" >&2; exit 1; }
done
git -C "${zrodla}" rev-parse HEAD > "${robocze}/sync/WYDANIE-COMMIT"

sudo install -d -o root -g root -m 0755 "${root}/wydania"
sudo cp -a "${robocze}/sync" "${cel}"
sudo chown -R root:root "${cel}"
sudo chmod -R a-w,a+rX "${cel}"
sudo ln -sfn "${cel}" "${root}/${etap}"
echo "Wydanie ${znacznik} ustawione na etapie ${etap}: ${root}/${etap} → ${cel}"
