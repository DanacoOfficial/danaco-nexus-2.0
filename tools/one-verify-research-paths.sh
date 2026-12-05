#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/one-verify-research-paths.sh
# Responsibility:   Implements one-verify-research-paths.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Kontrola F1: każda ścieżka drzewa Chromium wymieniona w docs/architecture/one/research/*.md musi istnieć w przypiętej wersji.
# Za ścieżkę Chromium uznawany jest tekst w `...` zaczynający się od katalogu głównego drzewa (np. `content/…`).
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
src="${CHROMIUM_SRC:-${root}/chromium/src}"
top_dirs="$(cd "${src}" && find . -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | grep -vx nexus | paste -sd'|')"  # src/nexus to nakładka, nie Chromium
missing=0
checked=0
while IFS=: read -r file path; do
  path="${path%%)*}"
  checked=$((checked + 1))
  if [[ ! -e "${src}/${path}" ]]; then
    echo "BRAK: ${path} (${file#"${root}/"})"
    missing=$((missing + 1))
  fi
done < <(grep -oE "\`(${top_dirs})/[A-Za-z0-9_./+-]*\`" "${root}"/docs/architecture/one/research/*.md | tr -d '`' | sort -u)
echo "Sprawdzono ścieżek: ${checked}, brakujących: ${missing}"
[[ ${missing} -eq 0 ]]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
