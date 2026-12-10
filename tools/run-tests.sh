#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/run-tests.sh
# Responsibility:   Implements run-tests.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Testy składników repozytorium; każdy składnik jest testowany niezależnie od pozostałych.
#   tools/run-tests.sh                      wszystkie składniki i testy przekrojowe
#   tools/run-tests.sh services/chat-api    wskazane składniki (katalogi względem korzenia)
#   tools/run-tests.sh fast                 bez składników wymagających usług (PostgreSQL, Valkey, kontenery)
#   tools/run-tests.sh services             tylko składniki wymagające usług (uzupełnienie trybu fast)
# Wymaga wcześniej: `pnpm install` i `uv sync --all-packages`. Kod wyjścia: 0, gdy wszystkie składniki przeszły.
set -u
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$KORZEN" || exit 2

# Wywołany z haka git (pre-push) skrypt dziedziczy GIT_DIR i pokrewne zmienne; testy tworzą własne repozytoria
# i bez ich usunięcia zapisywałyby commity i ustawienia w repozytorium wywołującego.
# shellcheck disable=SC2046
unset $(git rev-parse --local-env-vars)

TRYB=all
ARGUMENTY=("$@")
if [ "${1:-}" = fast ]; then
  TRYB=fast
  ARGUMENTY=()
fi
# Krótka ścieżka katalogu tymczasowego testów: gniazda PostgreSQL i Valkey mają limit długości ścieżki (107 znaków).
BASETEMP="${DANACO_NEXUS_2_TEST_TMPDIR:-${TMPDIR:-/tmp}/nexus-tests}"
mkdir -p "${BASETEMP%/*}"
MARKER=(--basetemp="${BASETEMP}")

#: Składniki, których testy uruchamiają PostgreSQL, Valkey albo kontenery; tryb `fast` ich nie obejmuje.
WYMAGAJACE_USLUG=(
  services/account-panel-api services/cloud-api services/one-sync-server
  packages/events-python packages/events-ts
  tests/integration/accounts tests/integration/agent tests/integration/ai tests/integration/billing tests/integration/platform
  tests/e2e/agent
)
if [ "${TRYB}" = all ] && [ "${1:-}" = services ]; then
  TRYB=services
  ARGUMENTY=("${WYMAGAJACE_USLUG[@]}")
fi

if [ "${#ARGUMENTY[@]}" -gt 0 ]; then
  SKLADNIKI=("${ARGUMENTY[@]%/}")
else
  mapfile -t SKLADNIKI < <(find apps services packages tools deploy -mindepth 1 -maxdepth 1 -type d | sort)
  SKLADNIKI+=(tests/contract tests/standard)
  mapfile -t PRZEKROJOWE < <(find tests/integration tests/e2e -mindepth 1 -maxdepth 1 -type d 2> /dev/null | sort)
  SKLADNIKI+=("${PRZEKROJOWE[@]}")
  if [ "${TRYB}" = fast ]; then
    mapfile -t SKLADNIKI < <(printf '%s\n' "${SKLADNIKI[@]}" | grep -vxFf <(printf '%s\n' "${WYMAGAJACE_USLUG[@]}"))
  fi
fi

BLEDY=()
URUCHOMIONE=0

uruchom() {
  local nazwa="$1"
  shift
  echo "=== ${nazwa}: $*"
  URUCHOMIONE=$((URUCHOMIONE + 1))
  "$@" || BLEDY+=("${nazwa}")
}

for dir in "${SKLADNIKI[@]}"; do
  [ -d "${dir}" ] || { echo "brak składnika: ${dir}" >&2; BLEDY+=("${dir}"); continue; }
  if [ -f "${dir}/go.mod" ]; then
    uruchom "${dir}" bash -c "cd '${dir}' && go test ./..."
  elif [ -f "${dir}/pyproject.toml" ] && find "${dir}" \( -name 'test_*.py' -o -name '*_test.py' \) -not -path '*/node_modules/*' -not -path '*/.venv/*' | grep -q .; then
    uruchom "${dir}" bash -c "cd '${dir}' && uv run --all-packages --frozen pytest $(printf '%q ' "${MARKER[@]}")"
  elif [ -f "${dir}/package.json" ] && grep -q '"test"' "${dir}/package.json"; then
    uruchom "${dir}" pnpm --dir "${dir}" run test
  elif find "${dir}" -name 'test_*.py' -not -path '*/node_modules/*' | grep -q .; then
    uruchom "${dir}" uv run --all-packages --frozen pytest "${MARKER[@]}" "${dir}"
  elif find "${dir}" -name '*.test.mjs' -not -path '*/node_modules/*' | grep -q .; then
    uruchom "${dir}" bash -c "cd '${dir}' && node --test tests/"
  else
    echo "--- ${dir}: brak testów, pominięto"
  fi
done

# Testy systemu wyglądu: wspólna konfiguracja vitest obejmuje wszystkie pakiety design-*.
if [ "${#ARGUMENTY[@]}" -eq 0 ] && [ -f tools/design-config/vitest.config.ts ]; then
  uruchom design pnpm exec vitest run --config tools/design-config/vitest.config.ts
fi

echo
echo "Uruchomiono składników: ${URUCHOMIONE}; niezdane: ${#BLEDY[@]}"
if [ "${#BLEDY[@]}" -gt 0 ]; then
  printf ' - %s\n' "${BLEDY[@]}"
  exit 1
fi

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
