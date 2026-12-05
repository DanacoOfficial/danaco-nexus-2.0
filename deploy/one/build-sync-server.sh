#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/one/build-sync-server.sh
# Responsibility:   Implements build-sync-server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
#
# Buduje artefakt serwera Sync Nexus One (services/one-sync-server, ADR-0042) z zatwierdzonego kodu.
# Użycie: deploy/one/build-sync-server.sh <katalog wyjściowy> [katalog repozytorium]
# Artefakt (katalog wyjściowy): dist/, drizzle/ (migracje SQL), node_modules produkcyjne, package.json, COMMIT.
# Uruchomienie artefaktu: `node dist/main.js` w katalogu artefaktu, konfiguracja zmiennymi środowiska (deploy/one/env.example).
set -euo pipefail

output="${1:?Podaj katalog wyjściowy artefaktu}"
repo="${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
service="services/one-sync-server"

if [[ -e "${output}" && -n "$(ls -A "${output}")" ]]; then
  echo "Katalog wyjściowy ${output} nie jest pusty" >&2
  exit 1
fi
if [[ -n "$(git -C "${repo}" status --porcelain -- "${service}" databases/migrations/one)" ]]; then
  echo "Niezatwierdzone zmiany w ${service} lub databases/migrations/one — artefakt powstaje wyłącznie z zatwierdzonego kodu" >&2
  exit 1
fi

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT

# Budowa z czystego klonu: artefakt nie zależy od drzewa roboczego, a `pnpm deploy` (przycina zależności)
# nie narusza node_modules repozytorium deweloperskiego.
git clone --quiet --no-hardlinks "${repo}" "${work}/repository"
source_dir="${work}/repository"
pnpm --dir "${source_dir}" install --frozen-lockfile --filter "@nexus/one-sync-server..."
pnpm --dir "${source_dir}" --filter "@nexus/one-sync-server" build
# `--legacy`: układ zgodny z dotychczasowym `pnpm deploy` (bez wstrzykiwania pakietów obszaru roboczego).
pnpm --dir "${source_dir}" --filter "@nexus/one-sync-server" deploy --legacy --prod "${work}/artifact"
# `pnpm deploy` pomija katalogi ignorowane przez git: kod skompilowany i migracje dokładane jawnie.
cp -a "${source_dir}/${service}/dist" "${work}/artifact/dist"
cp -a "${source_dir}/databases/migrations/one" "${work}/artifact/drizzle"
for required in dist/main.js drizzle/meta/_journal.json; do
  [[ -f "${work}/artifact/${required}" ]] || { echo "Artefakt bez ${required}" >&2; exit 1; }
done
git -C "${source_dir}" rev-parse HEAD > "${work}/artifact/COMMIT"

mkdir -p "${output}"
cp -a "${work}/artifact/." "${output}/"
echo "Artefakt serwera Sync zapisany w ${output} (commit $(cat "${output}/COMMIT"))"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
