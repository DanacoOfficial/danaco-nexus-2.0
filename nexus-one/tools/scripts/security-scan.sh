#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Nexus One — skany bezpieczeństwa repozytorium. Wyniki w logs/security/<narzędzie>-<repo>.*;
# kod wyjścia 1, gdy którykolwiek skan zgłosi problem o wysokiej lub krytycznej wadze.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
out="${root}/logs/security"
mkdir -p "${out}"
components=(apps/browser apps/sync-server apps/update-server)
status=0
# semgrep zapisuje ustawienia i pamięć podręczną w $HOME, który jest zamknięty do zapisu.
export SEMGREP_SETTINGS_FILE="${XDG_CACHE_HOME:-${TMPDIR:-/tmp}}/semgrep/settings.yml" \
  SEMGREP_VERSION_CACHE_PATH="${XDG_CACHE_HOME:-${TMPDIR:-/tmp}}/semgrep/version" \
  SEMGREP_LOG_FILE="${out}/semgrep.log"
mkdir -p "$(dirname "${SEMGREP_SETTINGS_FILE}")"

step() { printf '== %s\n' "$*"; }
fail() { printf '!! %s\n' "$*"; status=1; }

# Jedno repozytorium projektu (ADR-0052): sekrety w całej historii sprawdzane raz.
step "gitleaks (historia repozytorium)"
gitleaks git --config "${root}/tools/scripts/gitleaks.toml" --no-banner --redact --report-format json \
  --report-path "${out}/gitleaks.json" "${root}" > "${out}/gitleaks.log" 2>&1 \
  || fail "gitleaks: wykryto sekrety w historii repozytorium"

# Blokady zależności i moduł Go leżą w korzeniu repozytorium (jeden obszar pnpm i jeden go.mod).
while IFS= read -r -d '' lockfile; do
  name="$(dirname "${lockfile#"${root}/"}" | tr '/' '-')"
  step "osv-scanner ${lockfile#"${root}/"}"
  osv-scanner scan --lockfile "${lockfile}" --format json \
    > "${out}/osv-${name}.json" 2> "${out}/osv-${name}.log" \
    || fail "osv-scanner: podatne zależności w ${lockfile#"${root}/"}"
done < <(find "${root}" -name pnpm-lock.yaml -not -path '*/node_modules/*' -not -path "${root}/logs/*" -print0)

step "govulncheck apps/update-server"
# Wspólna pamięć modułów Go jest tylko do odczytu dla kont; govulncheck pobiera się do pamięci konta.
(cd "${root}" && GOMODCACHE="/danaco-nexus/danaco-cache/konta/$(id -un)/go/pkg/mod" go run golang.org/x/vuln/cmd/govulncheck@latest ./apps/update-server/...) \
  > "${out}/govulncheck.log" 2>&1 || fail "govulncheck: podatności w apps/update-server"

for component in "${components[@]}"; do
  repo="${component##*/}"
  dir="${root}/${component}"
  [[ -d "${dir}" ]] || continue
  step "semgrep ${repo}"
  semgrep scan --config p/ci --config p/owasp-top-ten --config p/typescript --config p/nodejs \
    --config p/golang --severity ERROR --metrics off --json --output "${out}/semgrep-${repo}.json" \
    --exclude node_modules --exclude dist --exclude coverage --exclude '*.test.ts' --exclude test \
    "${dir}" > "${out}/semgrep-${repo}.log" 2>&1
  findings="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["results"]))' "${out}/semgrep-${repo}.json" 2>/dev/null || echo "?")"
  [[ "${findings}" == "0" ]] || fail "semgrep: ${findings} wyników ERROR w ${repo}"
done

exit "${status}"
