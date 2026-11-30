#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Pobiera drzewo Chromium w wersji przypiętej w CHROMIUM_VERSION (bez historii) i uruchamia hooki.
# Wymaga depot_tools w PATH. Katalog drzewa: $CHROMIUM_ROOT (domyślnie ../chromium względem repozytorium).
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
version="$(tr -d '[:space:]' < "${repo_dir}/CHROMIUM_VERSION")"
chromium_root="${CHROMIUM_ROOT:-${repo_dir}/../chromium}"
# Systemy docelowe oddzielone spacją, np. NEXUS_TARGET_OS="linux win" (budowa Windows z Linuksa: narzędzia MSVC
# z /danaco-nexus/danaco-programs/kod/msvc, zmienne z pakiet-chromium/chromium.env wczytane przed uruchomieniem skryptu).
read -r -a target_os_list <<< "${NEXUS_TARGET_OS:-linux}"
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
