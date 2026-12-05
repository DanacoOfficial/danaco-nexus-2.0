#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/build.sh
# Responsibility:   Implements build.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Buduje wariant przeglądarki. Użycie: scripts/build.sh <wariant> [cele...]
#   wariant — nazwa pliku z src/build/args bez rozszerzenia .gn (np. linux_x64_dev, linux_x64_official)
#   cele    — domyślnie: chrome
# Zmienne: CHROMIUM_ROOT (drzewo), DANACO_NEXUS_2_JOBS (równoległość, domyślnie liczba rdzeni),
#          DANACO_NEXUS_2_GN_ARGS (dodatkowe argumenty GN z potoku wydań, np. klucz CUP: nexus_cup_public_key="…").
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
src="${CHROMIUM_ROOT:?Ustaw CHROMIUM_ROOT na katalog drzewa Chromium}/src"
variant="${1:?Podaj wariant, np. linux_x64_dev}"
shift
targets=("${@:-chrome}")
args_file="${repo_dir}/src/build/args/${variant}.gn"
[[ -f "${args_file}" ]] || { echo "Brak pliku ${args_file}" >&2; exit 1; }

out_dir="out/${variant}"
# Chromium uruchamia własne toolchainy z drzewa (np. Go w third_party/dawn/tools/golang).
# GOROOT hosta wskazywałby im narzędzia innej wersji ("compile: version ... does not match").
unset GOROOT GOTOOLCHAIN
cd "${src}"
mkdir -p "${out_dir}"
# args.gn importuje plik wariantu z nakładki, żeby zmiana argumentów w repozytorium działała bez kopiowania.
printf 'import("//nexus/build/args/%s.gn")\n' "${variant}" > "${out_dir}/args.gn"
if [[ -n "${DANACO_NEXUS_2_GN_ARGS:-}" ]]; then
  printf '%s\n' "${DANACO_NEXUS_2_GN_ARGS}" >> "${out_dir}/args.gn"
fi
gn gen "${out_dir}"
# Wspólna lokalna pamięć akcji siso między drzewami i katalogami out/ (use_siso=true, bez zdalnego serwera).
siso_cache="${DANACO_NEXUS_2_SISO_CACHE:-${XDG_CACHE_HOME:-${HOME}/.cache}/nexus-siso}"
autoninja -C "${out_dir}" -j "${DANACO_NEXUS_2_JOBS:-$(nproc)}" -local_cache_enable -cache_dir="${siso_cache}" "${targets[@]}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
