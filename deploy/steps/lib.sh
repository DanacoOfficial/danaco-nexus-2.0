#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/steps/lib.sh
# Responsibility:   Implements lib.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
#
# Funkcje wspólne skryptów deploy/steps/build-<element> i deploy/steps/activate-<element>; plik jest wczytywany
# (`source`), nie uruchamiany. Skrypty budowy kopiują go do wydania, bo skrypty aktywacji działają z katalogu wydania.

# Kończy skrypt, gdy brakuje któregoś z podanych programów w PATH.
require_tools() {
  local tool
  for tool in "$@"; do
    command -v "${tool}" > /dev/null 2>&1 || {
      echo "brak programu ${tool} w PATH" >&2
      exit 1
    }
  done
}

# Nazwy dystrybucji Pythona składników podanych katalogów (z pliku pyproject.toml każdego katalogu).
python_package_names() {
  local directory
  for directory in "$@"; do
    [ -f "${directory}/pyproject.toml" ] || continue
    python3 -c 'import sys, tomllib; print(tomllib.load(open(sys.argv[1], "rb"))["project"]["name"])' \
      "${directory}/pyproject.toml"
  done
}

# Koła wszystkich składników obszaru roboczego uv oraz plik requirements.txt z zależnościami zewnętrznymi
# wskazanych pakietów, przypiętymi blokadą uv.lock. Użycie: python_artifact WYJŚCIE PAKIET...
python_artifact() {
  local output="$1"
  shift
  local package
  mkdir -p "${output}/wheels"
  uv build --all-packages --wheel --out-dir "${output}/wheels"
  for package in "$@"; do
    uv export --frozen --no-hashes --no-header --no-emit-workspace --package "${package}"
  done | sort -u > "${output}/requirements.txt"
}

# Instalacja skryptów kroków i funkcji wspólnych w wydaniu oraz zapis commita. Użycie: finish_build WYJŚCIE ELEMENT
finish_build() {
  local output="$1" element="$2"
  install -d "${output}/deploy/steps"
  install -m 0755 "deploy/steps/activate-${element}" "${output}/deploy/steps/activate-${element}"
  install -m 0644 deploy/steps/lib.sh "${output}/deploy/steps/lib.sh"
  printf '%s\n' "${DANACO_COMMIT:?brak DANACO_COMMIT}" > "${output}/VERSION"
}

# Kopiuje ścieżki względne wobec korzenia repozytorium do wydania, zachowując układ katalogów.
copy_paths() {
  local output="$1"
  shift
  local path
  for path in "$@"; do
    [ -e "${path}" ] || {
      echo "brak ${path} w źródle" >&2
      exit 1
    }
    cp -a --parents "${path}" "${output}/"
  done
}

# Buduje składnik z pnpm i kopiuje jego katalog dist do wydania. Użycie: web_dist WYJŚCIE KATALOG NAZWA
web_dist() {
  local output="$1" directory="$2" name="$3"
  grep -q '"build"' "${directory}/package.json" || return 0
  pnpm --dir "${directory}" run build
  [ -d "${directory}/dist" ] || {
    echo "brak ${directory}/dist po budowie" >&2
    exit 1
  }
  mkdir -p "${output}/web"
  cp -a "${directory}/dist" "${output}/web/${name}"
}

# Wczytuje zmienne aktywacji (adresy baz ról migratora) z pliku wskazanego zmienną DANACO_NEXUS_2_ACTIVATION_ENV_FILE albo
# z pliku config/activate.env elementu w katalogu środowiska projektu; brak pliku oznacza zmienne już ustawione.
load_activation_env() {
  local file="${DANACO_NEXUS_2_ACTIVATION_ENV_FILE:-${DANACO_PROJECT_DIR:-}/environments/${DANACO_STAGE:-}/${DANACO_ELEMENT:-}/config/activate.env}"
  if [ -f "${file}" ]; then
    set -a
    # shellcheck disable=SC1090
    . "${file}"
    set +a
  fi
}

# Środowisko Pythona wydania z kół i pliku requirements.txt. Użycie: install_python PAKIET...
install_python() {
  require_tools uv
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python --find-links wheels -r requirements.txt "$@"
}

# Sprawdza, że katalog wydania ma plik VERSION; skrypty aktywacji elementów bez migracji kończą się tym sprawdzeniem.
verify_release() {
  [ -f VERSION ] || {
    echo "brak pliku VERSION w wydaniu $(pwd)" >&2
    exit 1
  }
}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
