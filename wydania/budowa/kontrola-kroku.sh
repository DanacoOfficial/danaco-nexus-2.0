#!/usr/bin/env bash
# Kontrola jakości gałęzi kroku: nexus-releases gate z narzędziem z repositories/danaco-nexus-2.0/wydania (main).
# Użycie: kontrola-kroku.sh <katalog składnika w drzewie roboczym> <identyfikator kroku>
# Każdy przebieg zapisuje się do build/workspace/dzienniki/<krok>/<czas UTC>/ (gate.txt, gate.json, wyjścia);
# kopia ostatniego gate.txt i gate.json leży w dzienniki/<krok>/. Na ekran tylko czerwone kontrole.
set -uo pipefail
DRZEWO=$1
KROK=$2
B=/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/workspace
KATALOG=$B/dzienniki/$KROK
LOG=$KATALOG/$(date -u +%Y%m%d-%H%M%S)
VENV=$TMPDIR/venv-$KROK
mkdir -p "$LOG"
cd "$DRZEWO" || exit 2
# repozytoria elementów (repositories/nexus-<element>) nie mają zdalnego: bazą PR dla kontroli jakości jest lokalny main; ref istnieje tylko
# na czas kontroli jakości, bo nieaktualny origin/main zafałszowałby diff kolejnego przebiegu
if ! git remote | grep -q .; then
  git update-ref refs/remotes/origin/main main
  trap 'git update-ref -d refs/remotes/origin/main' EXIT
fi
export UV_PROJECT_ENVIRONMENT=$VENV
# media witryny są poza gitem (build/workspace/media); strona kopiuje je przy budowie
export NEXUS_MEDIA_DIR=${NEXUS_MEDIA_DIR:-$B/media/witryna}
PRZYG=0
{
  if [ -f pyproject.toml ]; then uv sync -q --frozen --all-groups || PRZYG=1; fi
  if [ -f pnpm-lock.yaml ]; then pnpm install --frozen-lockfile --silent || PRZYG=1; fi
  # pakiety przestrzeni roboczej muszą być zbudowane, zanim kontrole typów zobaczą ich deklaracje
  if [ -f pnpm-workspace.yaml ]; then pnpm -r --if-present --silent build || PRZYG=1; fi
} > "$LOG/przygotowanie.txt" 2>&1
export PATH=$VENV/bin:$DRZEWO/node_modules/.bin:$B/srodowiska-python/narzedzie-bramki/bin:$PATH
nexus-releases gate --event pr --report "$LOG/gate.json" > "$LOG/gate-wyjscie.txt" 2>&1
KOD=$?
{
  echo "Polecenie: nexus-releases gate --event pr (narzędzie: repositories/danaco-nexus-2.0/wydania $(git -C "$B/../../repositories/danaco-nexus-2.0" rev-parse --short origin/main))"
  echo "Data: $(date -u '+%Y-%m-%d %H:%M UTC')"
  echo "Commit: $(git rev-parse --short HEAD)"
  if [ "$KOD" -eq 0 ] && [ "$PRZYG" -eq 0 ]; then WYNIK=ZIELONA; else WYNIK=CZERWONA; fi
  echo "Wynik: $WYNIK (kod $KOD, przygotowanie $PRZYG)"
  echo
  cat "$LOG/przygotowanie.txt" "$LOG/gate-wyjscie.txt"
} > "$LOG/gate.txt"
cp "$LOG/gate.txt" "$KATALOG/gate.txt"
[ -f "$LOG/gate.json" ] && cp "$LOG/gate.json" "$KATALOG/gate.json"
grep -E 'CZERWONA|BLAD|FAILED|Wynik:|niezaliczone' "$LOG/gate.txt" | head -40
if [ "$PRZYG" -ne 0 ]; then tail -5 "$LOG/przygotowanie.txt"; fi
exit $(( KOD || PRZYG ))
