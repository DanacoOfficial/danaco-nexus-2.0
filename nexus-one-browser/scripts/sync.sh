#!/usr/bin/env bash
# Pobiera drzewo Chromium w wersji przypiętej w CHROMIUM_VERSION (bez historii) i uruchamia hooki.
# Wymaga depot_tools w PATH. Katalog drzewa: $CHROMIUM_ROOT (domyślnie ../chromium względem repozytorium).
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
version="$(tr -d '[:space:]' < "${repo_dir}/CHROMIUM_VERSION")"
chromium_root="${CHROMIUM_ROOT:-${repo_dir}/../chromium}"
target_os="${NEXUS_TARGET_OS:-linux}"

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
target_os = ["${target_os}"]
GCLIENT

gclient sync --no-history --shallow -D --force --reset --nohooks --jobs 16
gclient runhooks
echo "Chromium ${version} zsynchronizowany w ${chromium_root}/src"
