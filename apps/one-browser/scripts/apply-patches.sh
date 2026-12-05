#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/apply-patches.sh
# Responsibility:   Implements apply-patches.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Nakłada nakładkę Nexus na drzewo Chromium:
#   1) montuje katalog src/ repozytorium jako src/nexus drzewa Chromium (dowiązanie — kod Nexus edytowany w repozytorium nakładki),
#   2) kopiuje pliki z overrides/ do src/ (ścieżki 1:1),
#   3) nakłada łatki z patches/series w podanej kolejności,
#   4) zmienia nazwę produktu w napisach GRIT i przenosi ich tłumaczenia (scripts/rebrand-strings.py).
# Skrypt jest idempotentny: przed nałożeniem przywraca stan drzewa do przypiętego tagu.
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
src="${CHROMIUM_ROOT:?Ustaw CHROMIUM_ROOT na katalog drzewa Chromium}/src"
version="$(tr -d '[:space:]' < "${repo_dir}/CHROMIUM_VERSION")"

[[ -d "${src}/.git" ]] || { echo "Brak drzewa Chromium w ${src} — uruchom scripts/sync.sh" >&2; exit 1; }
cd "${src}"

current="$(git describe --tags --exact-match HEAD 2>/dev/null || true)"
if [[ "${current}" != "${version}" ]]; then
  echo "Drzewo jest na '${current}', oczekiwano '${version}' — uruchom scripts/sync.sh" >&2
  exit 1
fi

# Przywrócenie plików zmienionych poprzednim nałożeniem; pliki nieśledzone (out/, zależności gclient) zostają.
# `reset --hard`, nie `checkout -- .`: `git apply --3way` zapisuje łatki także w indeksie, a `checkout` przywracałby
# pliki z indeksu (z łatkami poprzedniego nałożenia) i kolejne nałożenie kończyłoby się konfliktami.
git reset -q --hard HEAD
if [[ -f "${repo_dir}/overrides/.created" ]]; then
  while IFS= read -r created; do rm -f -- "${src}/${created}"; done < "${repo_dir}/overrides/.created"
fi

ln -sfn "${repo_dir}/src" "${src}/nexus"

created_list="$(mktemp)"
if [[ -d "${repo_dir}/overrides/src" ]]; then
  (cd "${repo_dir}/overrides/src" && find . -type f -printf '%P\n') | while IFS= read -r rel; do
    git ls-files --error-unmatch -- "${rel}" >/dev/null 2>&1 || echo "${rel}" >> "${created_list}"
    mkdir -p "$(dirname "${rel}")"
    cp -- "${repo_dir}/overrides/src/${rel}" "${rel}"
  done
fi
mv "${created_list}" "${repo_dir}/overrides/.created"

applied=0
if [[ -f "${repo_dir}/patches/series" ]]; then
  while IFS= read -r patch; do
    [[ -z "${patch}" || "${patch}" == \#* ]] && continue
    git apply --3way --whitespace=nowarn "${repo_dir}/patches/${patch}"
    applied=$((applied + 1))
  done < "${repo_dir}/patches/series"
fi
# Nazwa produktu w napisach interfejsu i ich tłumaczeniach (ADR-0031).
python3 "${repo_dir}/scripts/rebrand-strings.py" "${src}"
echo "Nakładka Nexus nałożona na Chromium ${version}: łatek ${applied}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
