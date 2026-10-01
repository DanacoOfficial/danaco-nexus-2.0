#!/usr/bin/env bash
# Renderuje jednostkę serwera Sync z szablonu i pliku wartości etapu (składnia @NAZWA@ jak w Nexusie;
# pusta albo brakująca wartość to błąd). Użycie: sync/renderuj.sh <przedsionek|produkcja> > <plik .service>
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
printf '# Wygenerowano z sync/szablony/nexus-one-sync.service.szablon i sync/%s.env (nexus-infra).\n%s\n' \
  "${etap}" "${tresc}"
