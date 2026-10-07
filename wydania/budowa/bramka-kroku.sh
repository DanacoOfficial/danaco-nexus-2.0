#!/usr/bin/env bash
# Bramka gałęzi kroku: nexus-releases gate z narzędziem z repozytorium/wydania (main).
# Użycie: bramka-kroku.sh <katalog składnika w drzewie roboczym> <identyfikator kroku>
# Pełny wynik: materialy/budowa/logs/<krok>/gate.txt i gate.json; na ekran tylko czerwone kontrole.
set -uo pipefail
DRZEWO=$1
KROK=$2
B=/danaco-projects/danaco-nexus-2.0/materialy/budowa
LOG=$B/logs/$KROK
VENV=$TMPDIR/venv-$KROK
mkdir -p "$LOG"
cd "$DRZEWO" || exit 2
# kod/ elementów nie ma zdalnego: bazą PR dla kontroli bramki jest lokalny main
git remote | grep -q . || git update-ref refs/remotes/origin/main main
export UV_PROJECT_ENVIRONMENT=$VENV
# media witryny są poza gitem (materialy/budowa/media); strona kopiuje je przy budowie
export NEXUS_MEDIA_DIR=${NEXUS_MEDIA_DIR:-$B/media/witryna}
{
  [ -f pyproject.toml ] && uv sync -q --frozen --all-groups
  [ -f pnpm-lock.yaml ] && pnpm install --frozen-lockfile --silent
  # pakiety przestrzeni roboczej muszą być zbudowane, zanim kontrole typów zobaczą ich deklaracje
  [ -f pnpm-workspace.yaml ] && pnpm -r --if-present --silent build
} > "$LOG/przygotowanie.txt" 2>&1
PRZYG=$?
export PATH=$VENV/bin:$DRZEWO/node_modules/.bin:$B/venvs/gate-tool/bin:$PATH
nexus-releases gate --event pr --report "$LOG/gate.json" > "$LOG/gate-wyjscie.txt" 2>&1
KOD=$?
{
  echo "Polecenie: nexus-releases gate --event pr (narzędzie: repozytorium/wydania $(git -C $B/../../repozytorium rev-parse --short origin/main))"
  echo "Data: $(date -u '+%Y-%m-%d %H:%M UTC')"
  echo "Commit: $(git rev-parse --short HEAD)"
  echo "Wynik: $([ $KOD -eq 0 ] && [ $PRZYG -eq 0 ] && echo ZIELONA || echo CZERWONA) (kod $KOD, przygotowanie $PRZYG)"
  echo
  cat "$LOG/przygotowanie.txt" "$LOG/gate-wyjscie.txt"
} > "$LOG/gate.txt"
grep -E 'CZERWONA|BLAD|FAILED|Wynik:' "$LOG/gate.txt" | head -40
[ $PRZYG -ne 0 ] && tail -5 "$LOG/przygotowanie.txt"
exit $(( KOD || PRZYG ))
