#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Buduje przeglądarkę Nexus One: synchronizacja drzewa Chromium, nałożenie nakładki, budowa wariantu.
# Użycie: deploy/one/build-browser.sh <wariant> [cele GN...]   (wariant: nazwa pliku z apps/one-browser/src/build/args)
# Zmienne: CHROMIUM_ROOT (wymagana, drzewo poza repozytorium), DEPOT_TOOLS_DIR (wymagana), NEXUS_JOBS,
# NEXUS_SISO_CACHE, NEXUS_GN_ARGS, NEXUS_TARGET_OS (wzór: deploy/one/env.example).
# Drzewo Chromium i wyniki budowy leżą poza repozytorium; skrypt niczego w nim nie zapisuje.
set -euo pipefail

variant="${1:?Podaj wariant, np. linux_x64_dev}"
shift
: "${CHROMIUM_ROOT:?Ustaw CHROMIUM_ROOT na katalog drzewa Chromium}"
: "${DEPOT_TOOLS_DIR:?Ustaw DEPOT_TOOLS_DIR na katalog depot_tools}"
scripts="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../apps/one-browser/scripts" && pwd)"

export PATH="${DEPOT_TOOLS_DIR}:${PATH}" DEPOT_TOOLS_METRICS=0
"${scripts}/sync.sh"
"${scripts}/apply-patches.sh"
"${scripts}/build.sh" "${variant}" "$@"
