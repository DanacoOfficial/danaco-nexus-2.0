#!/usr/bin/env bash
# Kontrola dokumentacji: każdy blok ```mermaid w docs/**/*.md musi się wyrenderować (mmdc, Mermaid CLI).
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
total=0
failed=0
while IFS= read -r file; do
  python3 - "${file}" "${work}" <<'PY'
import pathlib, re, sys
source, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
blocks = re.findall(r"```mermaid\n(.*?)```", source.read_text(), re.S)
stem = str(source).replace("/", "_")
for index, block in enumerate(blocks):
    (work / f"{stem}__{index}.mmd").write_text(block)
PY
done < <(find "${root}/docs" -name '*.md' | sort)
for diagram in "${work}"/*.mmd; do
  [[ -e "${diagram}" ]] || continue
  total=$((total + 1))
  if ! mmdc -q -i "${diagram}" -o "${diagram%.mmd}.svg" >"${diagram}.log" 2>&1; then
    failed=$((failed + 1))
    echo "BŁĄD: $(basename "${diagram}")"
    head -5 "${diagram}.log"
  fi
done
echo "Diagramów: ${total}, błędnych: ${failed}"
[[ ${failed} -eq 0 ]]
