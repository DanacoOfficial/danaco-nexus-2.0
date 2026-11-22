#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Renderuje jednostkę serwera Sync z szablonu i pliku wartości etapu (składnia @NAZWA@ jak w Nexusie;
# pusta albo brakująca wartość to błąd). Użycie: deploy/renderuj.sh <przedsionek|produkcja> > danaco-nexus-2-nexus-one-sync-<etap>.service
set -euo pipefail
katalog="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
etap="${1:?Podaj etap}"
wartosci="${katalog}/${etap}.env"
[[ -f "${wartosci}" ]] || { echo "Brak pliku wartości ${wartosci}" >&2; exit 1; }
tresc="$(cat "${katalog}/szablony/nexus-one-sync.service.szablon")"
while IFS='=' read -r nazwa wartosc; do
  [[ -z "${nazwa}" || "${nazwa}" == \#* ]] && continue
  [[ -n "${wartosc}" ]] || { echo "Pusta wartość ${nazwa}" >&2; exit 1; }
  tresc="${tresc//@${nazwa}@/${wartosc}}"
done < "${wartosci}"
if grep -q '@[A-Z_]*@' <<< "${tresc}"; then
  echo "Nieuzupełnione znaczniki: $(grep -o '@[A-Z_]*@' <<< "${tresc}" | sort -u | tr '\n' ' ')" >&2
  exit 1
fi
printf '# Wygenerowano z deploy/szablony/nexus-one-sync.service.szablon i deploy/%s.env.\n%s\n' \
  "${etap}" "${tresc}"
