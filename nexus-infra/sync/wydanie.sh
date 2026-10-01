#!/usr/bin/env bash
# Buduje niezmienne wydanie serwera Sync Nexus One (tryb Sync nexus-account, ADR-0042) i ustawia je na etapie.
# Użycie: sync/wydanie.sh <przedsionek|produkcja> [katalog repozytorium Nexus One]
# Wydanie: /danaco/uslugi/nexus-one/sync/wersje/<RRRRMMDD-GGMMSS-commit>, etap: dowiązanie
# /danaco/uslugi/nexus-one/sync/<etap> (jednostka systemd czyta kod z dowiązania, nie z repozytorium).
set -euo pipefail
etap="${1:?Podaj etap: przedsionek albo produkcja}"
[[ "${etap}" == przedsionek || "${etap}" == produkcja ]] || { echo "Nieznany etap: ${etap}" >&2; exit 1; }
repo="${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
root="${NEXUS_ONE_USLUGI:-/danaco/uslugi/nexus-one}/sync"
[[ -z "$(git -C "${repo}" status --porcelain -- nexus-account)" ]] || {
  echo "Niezatwierdzone zmiany w ${repo}/nexus-account — wydanie powstaje wyłącznie z zatwierdzonego kodu" >&2
  exit 1
}
znacznik="$(date -u +%Y%m%d-%H%M%S)-$(git -C "${repo}" rev-parse --short HEAD)"
cel="${root}/wersje/${znacznik}"
robocze="$(mktemp -d)"
trap '/usr/bin/rm -rf "${robocze}"' EXIT

# Budowa z czystego klonu zatwierdzonego kodu: wydanie nie zależy od drzewa roboczego, a `pnpm deploy`
# (który przycina zależności) nie narusza node_modules repozytorium deweloperskiego.
git clone --quiet --no-hardlinks "${repo}" "${robocze}/repozytorium"
zrodla="${robocze}/repozytorium/nexus-account"
pnpm --dir "${zrodla}" install --frozen-lockfile --filter @nexus/account-service...
pnpm --dir "${zrodla}" --filter @nexus/account-service build
# `--legacy`: portal w tym samym obszarze roboczym ma zależność spoza niego (design system), co blokuje
# nowy tryb `pnpm deploy`; usługa jej nie używa.
pnpm --dir "${zrodla}" --filter @nexus/account-service deploy --legacy --prod "${robocze}/sync"
# `pnpm deploy` pomija katalogi ignorowane przez git: skompilowany kod (dist) dokładany jawnie.
cp -a "${zrodla}/service/dist" "${robocze}/sync/dist"
for wymagany in dist/sync-main.js drizzle-sync/meta/_journal.json; do
  [[ -f "${robocze}/sync/${wymagany}" ]] || { echo "Wydanie bez ${wymagany}" >&2; exit 1; }
done
git -C "${zrodla}" rev-parse HEAD > "${robocze}/sync/WYDANIE-COMMIT"

sudo install -d -o root -g root -m 0755 "${root}/wersje"
sudo cp -a "${robocze}/sync" "${cel}"
sudo chown -R root:root "${cel}"
sudo chmod -R a-w,a+rX "${cel}"
sudo ln -sfn "${cel}" "${root}/${etap}"
echo "Wydanie ${znacznik} ustawione na etapie ${etap}: ${root}/${etap} → ${cel}"
