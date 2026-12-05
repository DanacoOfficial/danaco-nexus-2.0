#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/sync.sh
# Responsibility:   Implements sync.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Pobiera drzewo Chromium w wersji przypiętej w CHROMIUM_VERSION (bez historii) i uruchamia hooki.
# Wymaga depot_tools w PATH. Katalog drzewa: $CHROMIUM_ROOT (wymagany).
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
version="$(tr -d '[:space:]' < "${repo_dir}/CHROMIUM_VERSION")"
chromium_root="${CHROMIUM_ROOT:?Ustaw CHROMIUM_ROOT na katalog drzewa Chromium}"
# Systemy docelowe oddzielone spacją, np. DANACO_NEXUS_2_TARGET_OS="linux win" (budowa Windows z Linuksa: # katalog wskazany zmiennymi środowiska depot_tools, np. DEPOT_TOOLS_WIN_TOOLCHAIN_BASE_URL).
read -r -a target_os_list <<< "${DANACO_NEXUS_2_TARGET_OS:-linux}"
target_os="$(printf '"%s", ' "${target_os_list[@]}")"
target_os="${target_os%, }"

command -v gclient >/dev/null || { echo "depot_tools nie jest w PATH" >&2; exit 1; }
mkdir -p "${chromium_root}"
cd "${chromium_root}"

cat > .gclient <<GCLIENT
solutions = [
  {
    "name": "src",
    "url": "https://chromium.googlesource.com/chromium/src.git@refs/tags/${version}",
    "managed": False,
    "custom_deps": {},
    "custom_vars": {
      "checkout_pgo_profiles": True,
    },
  },
]
target_os = [${target_os}]
GCLIENT

gclient sync --no-history --shallow -D --force --reset --nohooks --jobs 16
gclient runhooks
echo "Chromium ${version} zsynchronizowany w ${chromium_root}/src"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
