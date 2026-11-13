#!/usr/bin/env bash
# Kontrola badań nad Chromium: każda ścieżka drzewa Chromium wymieniona w docs/research/*.md musi istnieć w przypiętej wersji.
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
done < <(grep -oE "\`(${top_dirs})/[A-Za-z0-9_./+-]*\`" "${root}"/docs/research/*.md | tr -d '`' | sort -u)
echo "Sprawdzono ścieżek: ${checked}, brakujących: ${missing}"
[[ ${missing} -eq 0 ]]
