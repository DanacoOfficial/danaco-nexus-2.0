#!/usr/bin/env bash
# Nexus One — skany bezpieczeństwa obszaru roboczego (F10). Wyniki w logs/security/<narzędzie>-<repo>.*;
# kod wyjścia 1, gdy którykolwiek skan zgłosi problem o wysokiej lub krytycznej wadze.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out="${root}/logs/security"
mkdir -p "${out}"
repos=(nexus-account nexus-cloud nexus-copilot nexus-design-system nexus-infra nexus-one-browser)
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
gitleaks git --config "${root}/scripts/gitleaks.toml" --no-banner --redact --report-format json \
  --report-path "${out}/gitleaks.json" "${root}" > "${out}/gitleaks.log" 2>&1 \
  || fail "gitleaks: wykryto sekrety w historii repozytorium"

for repo in "${repos[@]}"; do
  dir="${root}/${repo}"
  [[ -d "${dir}" ]] || continue

  if [[ -f "${dir}/pnpm-lock.yaml" ]]; then
    step "osv-scanner ${repo}"
    osv-scanner scan --lockfile "${dir}/pnpm-lock.yaml" --format json \
      > "${out}/osv-${repo}.json" 2> "${out}/osv-${repo}.log" \
      || fail "osv-scanner: podatne zależności w ${repo}"
  fi
  if [[ -f "${dir}/update-server/go.mod" ]]; then
    step "govulncheck ${repo}"
    # Wspólna pamięć modułów Go jest tylko do odczytu dla kont; govulncheck pobiera się do pamięci konta.
    (cd "${dir}/update-server" && GOMODCACHE="/danaco/cache/konta/$(id -un)/go/pkg/mod" go run golang.org/x/vuln/cmd/govulncheck@latest ./...) \
      > "${out}/govulncheck-${repo}.log" 2>&1 || fail "govulncheck: podatności w ${repo}"
  fi

  step "semgrep ${repo}"
  semgrep scan --config p/ci --config p/owasp-top-ten --config p/typescript --config p/nodejs \
    --config p/golang --severity ERROR --metrics off --json --output "${out}/semgrep-${repo}.json" \
    --exclude node_modules --exclude dist --exclude coverage --exclude '*.test.ts' --exclude test \
    "${dir}" > "${out}/semgrep-${repo}.log" 2>&1
  findings="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["results"]))' "${out}/semgrep-${repo}.json" 2>/dev/null || echo "?")"
  [[ "${findings}" == "0" ]] || fail "semgrep: ${findings} wyników ERROR w ${repo}"

  while IFS= read -r dockerfile; do
    step "hadolint ${dockerfile#"${root}/"}"
    hadolint --failure-threshold error "${dockerfile}" >> "${out}/hadolint-${repo}.log" 2>&1 \
      || fail "hadolint: ${dockerfile#"${root}/"}"
  done < <(find "${dir}" -name Dockerfile -not -path '*/node_modules/*')
done

step "checkov nexus-infra (Helm, Compose, Dockerfile)"
checkov --directory "${root}/nexus-infra" --framework helm dockerfile --compact --quiet \
  --output json > "${out}/checkov-nexus-infra.json" 2> "${out}/checkov-nexus-infra.log" \
  || fail "checkov: niespełnione kontrole w nexus-infra"

for image in localhost/nexus-cloud:dev localhost/nexus-assistant:dev; do
  if podman image exists "${image}"; then
    name="${image##*/}"; name="${name%%:*}"
    step "trivy ${image}"
    podman save "${image}" -o "${out}/${name}.tar" && \
      trivy image --input "${out}/${name}.tar" --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 \
        --ignorefile "${root}/.trivyignore.yaml" \
        > "${out}/trivy-${name}.log" 2>&1 || fail "trivy: podatności HIGH/CRITICAL w ${image}"
    rm -f "${out}/${name}.tar"
  fi
done

exit "${status}"
