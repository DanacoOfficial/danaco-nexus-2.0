#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/ci/full-check.sh
# Responsibility:   Runs the full check of a branch before its merge into main: every check of the workflow ci.yml in one run with one summary.
# Dependencies:     tools/ci/check-commits.sh, tools/run-tests.sh, tools/standard/check-project-standard.py
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

#
# Pełna kontrola gałęzi przed scaleniem do main.
#
# Przepływ .github/workflows/ci.yml biegnie wyłącznie na żądanie (workflow_dispatch),
# raz, na czubku gałęzi przed scaleniem. Skrypt powtarza te same kontrole lokalnie
# na tym czubku i zapisuje jeden wynik dla jednego commita. Gałąź trafia do main
# dopiero, gdy podsumowanie nie ma ani jednego FAIL.
#
# Kroki biegną w tej kolejności, każdy w korzeniu repozytorium; po błędzie skrypt
# idzie dalej, aby jeden przebieg pokazał wszystkie błędy. Każdy krok zapisuje
# <out>/<krok>.log; skrypt zapisuje <out>/summary.txt (wiersz na krok: stan, krok,
# sekundy, przyczyna) i <out>/exit-code.txt, wypisuje podsumowanie i kończy się kodem.
#
#   head               commit, gałąź, wersje narzędzi; drzewo robocze musi być czyste
#   standard           tools/standard/check-project-standard.py --full
#   commits            tools/ci/check-commits.sh <base>..HEAD
#   secrets            gitleaks commitów <base>..HEAD i tools/secret-scan.sh --tree
#   shell-scripts      ShellCheck śledzonych skryptów *.sh
#   actionlint         składnia przepływów w .github/workflows
#   lint               pnpm -r run lint (eslint, prettier)
#   typecheck          pnpm -r run typecheck
#   ruff               ruff check .
#   build              pnpm -r run build
#   generated-files    budowa nie zmienia plików śledzonych (wygenerowane kontrakty, tokeny, style)
#   test               tools/run-tests.sh: wszystkie składniki, także z PostgreSQL, Valkey i kontenerami
#   home-site-content  pnpm run check:content witryny (schemat, rejestr, Free bez AI, język, media)
#   home-site-build    pnpm run build:both witryny (warianty production i staging)
#   home-site-checks   pnpm run check:build witryny (ceny, trasy, HTML, odnośniki, formularz, dokumenty prawne)
#   home-site-browser  pnpm run check:release --only weight,browser (waga stron, axe WCAG 2.2 AA,
#                      przewijanie poziome, cele dotyku, błędy konsoli)
#   audit-node         pnpm audit --audit-level high
#   audit-python       osv-scanner pliku uv.lock
#
# Krok jest pomijany (SKIP) wyłącznie wtedy, gdy brakuje potrzebnego narzędzia; przyczyna
# w podsumowaniu wskazuje narzędzie. SKIP nie jest zaliczeniem: gałąź jest scalana, gdy
# podsumowanie nie ma FAIL, a każdy SKIP zaakceptuje osoba scalająca.
#
# Użycie:
#
#   tools/ci/full-check.sh [--out <katalog>] [--base <ref>] [--only <kroki>]
#       [--skip <kroki>] [--allow-dirty] [--list]
#
#   --out          katalog dzienników; nie może istnieć albo musi być pusty;
#                  domyślnie $TMPDIR/nexus-full-check-<commit>-<czas>
#   --base         początek zakresu kroków commits i secrets; domyślnie origin/main
#   --only         tylko wymienione kroki (po przecinku)
#   --skip         wszystkie kroki poza wymienionymi (po przecinku)
#   --allow-dirty  krok head nie kończy się błędem przy zmianach w drzewie roboczym
#   --list         wypisuje nazwy kroków i kończy działanie
#
# Środowisko (opcjonalne): DOCKER_HOST dla testów z kontenerami (domyślnie gniazdo
# /var/run/docker.sock, gdy istnieje); SWC_NATIVE_BINDING_CACHE dla natywnego modułu SWC
# (domyślnie katalog konta w /tmp z prawami 0700).
#
# Kod wyjścia: 0 żaden krok nie zawiódł, 1 co najmniej jeden krok zawiódł, 2 błąd użycia.

# Funkcje kroków są wywoływane po nazwie z pętli na końcu skryptu.
# shellcheck disable=SC2329
set -uo pipefail

STEPS=(
  head standard commits secrets shell-scripts actionlint
  lint typecheck ruff build generated-files test
  home-site-content home-site-build home-site-checks home-site-browser
  audit-node audit-python
)

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

usage() {
  sed -n '/^# Użycie:/,/^# Środowisko/p' "${BASH_SOURCE[0]}" | sed '$d' | sed 's/^# \{0,1\}//' >&2
  exit 2
}

out=""
base="origin/main"
only=""
skip=""
allow_dirty=0
list=0

while [ $# -gt 0 ]; do
  case "$1" in
    --out) [ $# -ge 2 ] || usage; out="$2"; shift 2 ;;
    --base) [ $# -ge 2 ] || usage; base="$2"; shift 2 ;;
    --only) [ $# -ge 2 ] || usage; only="$2"; shift 2 ;;
    --skip) [ $# -ge 2 ] || usage; skip="$2"; shift 2 ;;
    --allow-dirty) allow_dirty=1; shift ;;
    --list) list=1; shift ;;
    -h | --help) usage ;;
    *) usage ;;
  esac
done

if [ "$list" -eq 1 ]; then
  printf '%s\n' "${STEPS[@]}"
  exit 0
fi

# Kończy skrypt błędem użycia, gdy nazwa nie jest krokiem.
validate_names() {
  local name step found
  for name in $(printf '%s' "$1" | tr ',' ' '); do
    found=0
    for step in "${STEPS[@]}"; do
      if [ "$step" = "$name" ]; then found=1; fi
    done
    if [ "$found" -eq 0 ]; then
      printf '[full-check] błąd: nieznany krok: %s\n' "$name" >&2
      exit 2
    fi
  done
}
if [ -n "$only" ] && [ -n "$skip" ]; then usage; fi
validate_names "$only"
validate_names "$skip"

selected() {
  local name="$1"
  if [ -n "$only" ]; then
    case ",$only," in *",$name,"*) return 0 ;; *) return 1 ;; esac
  fi
  case ",$skip," in *",$name,"*) return 1 ;; *) return 0 ;; esac
}

if [ -z "$out" ]; then
  short="$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo unknown)"
  out="${TMPDIR:-/tmp}/nexus-full-check-$short-$(date -u +%Y%m%dT%H%M%SZ)"
fi
if [ -e "$out" ] && [ -n "$(ls -A "$out")" ]; then
  printf '[full-check] błąd: katalog dzienników nie jest pusty: %s\n' "$out" >&2
  exit 2
fi
mkdir -p "$out"
out="$(cd "$out" && pwd)"

# Testy z kontenerami (testcontainers) korzystają z demona Dockera, gdy DOCKER_HOST nie jest ustawiony.
if [ -z "${DOCKER_HOST:-}" ] && [ -S /var/run/docker.sock ]; then
  export DOCKER_HOST=unix:///var/run/docker.sock
fi
# Natywny moduł SWC odrzuca katalog pamięci podręcznej, którego katalog nadrzędny jest zapisywalny dla innych kont.
if [ -z "${SWC_NATIVE_BINDING_CACHE:-}" ]; then
  SWC_NATIVE_BINDING_CACHE="/tmp/nexus-swc-cache-$(id -u)"
  export SWC_NATIVE_BINDING_CACHE
  mkdir -m 700 "$SWC_NATIVE_BINDING_CACHE" 2>/dev/null || [ -d "$SWC_NATIVE_BINDING_CACHE" ]
fi

skip_file=""

# Kończy krok jako pominięty; argument to przyczyna, która wskazuje narzędzie.
skip_step() {
  printf '%s\n' "$*" >"$skip_file"
  exit 77
}

# Kończy krok jako pominięty, gdy brakuje narzędzia. Argumenty: narzędzia.
need() {
  local tool
  for tool in "$@"; do
    command -v "$tool" >/dev/null 2>&1 || skip_step "brak narzędzia: $tool"
  done
}

# Odcisk stanu drzewa roboczego (zmiany śledzone i lista plików nieśledzonych).
tree_state() {
  git status --porcelain
  git diff | sha256sum
}

step_head() {
  git rev-parse HEAD
  git rev-parse --abbrev-ref HEAD
  git log -1 --format='%an <%ae>: %s'
  node --version
  pnpm --version
  uv --version
  git status --short
  if [ -n "$(git status --porcelain)" ] && [ "$allow_dirty" -ne 1 ]; then
    echo "drzewo robocze ma zmiany; zatwierdź je albo usuń, albo podaj --allow-dirty"
    exit 1
  fi
}

step_standard() {
  python3 -I tools/standard/check-project-standard.py --full
}

step_commits() {
  bash tools/ci/check-commits.sh "$base..HEAD"
}

step_secrets() {
  need gitleaks
  gitleaks git --no-banner --redact --log-opts="$base..HEAD" "$root"
  bash tools/secret-scan.sh --tree
}

step_shell_scripts() {
  need shellcheck
  git ls-files -z '*.sh' | xargs -0 --no-run-if-empty shellcheck --shell=bash
}

step_actionlint() {
  need actionlint
  actionlint -color
}

step_lint() {
  pnpm -r --no-bail --if-present run lint
}

step_typecheck() {
  pnpm -r --no-bail --if-present run typecheck
}

step_ruff() {
  uv run --frozen ruff check .
}

step_build() {
  pnpm -r --if-present run build
}

step_generated_files() {
  local before after
  before="$(tree_state)"
  pnpm -r --if-present run build >/dev/null
  after="$(tree_state)"
  if [ "$before" != "$after" ]; then
    echo "budowa zmieniła pliki śledzone; zatwierdź wygenerowane pliki albo usuń przyczynę:"
    git status --short
    git diff --stat
    exit 1
  fi
  echo "budowa nie zmienia plików śledzonych"
}

step_test() {
  need pg_ctl docker
  bash tools/run-tests.sh
}

step_home_site_content() {
  pnpm --dir apps/home-site run check:content
}

step_home_site_build() {
  pnpm --dir apps/home-site run build:both
}

step_home_site_checks() {
  pnpm --dir apps/home-site run check:build
}

step_home_site_browser() {
  pnpm --dir apps/home-site run check:release --only weight,browser
}

step_audit_node() {
  pnpm audit --audit-level high
}

step_audit_python() {
  need osv-scanner
  osv-scanner scan source --lockfile uv.lock
}

summary="$out/summary.txt"
: >"$summary"
failed=0
printf '[full-check] dzienniki: %s\n' "$out"

for name in "${STEPS[@]}"; do
  selected "$name" || continue
  function_name="step_${name//-/_}"
  log="$out/$name.log"
  skip_file="$out/$name.skip"
  started="$(date +%s)"
  printf '[full-check] %s\n' "$name"
  (
    cd "$root" || exit 1
    set -e
    "$function_name"
  ) >"$log" 2>&1
  code=$?
  seconds=$(($(date +%s) - started))
  case "$code" in
    0) printf 'PASS\t%s\t%ss\t\n' "$name" "$seconds" >>"$summary" ;;
    77)
      reason="$(cat "$skip_file" 2>/dev/null || echo pominięty)"
      printf 'SKIP\t%s\t%ss\t%s\n' "$name" "$seconds" "$reason" >>"$summary"
      ;;
    *)
      printf 'FAIL\t%s\t%ss\tkod wyjścia %s, dziennik %s\n' "$name" "$seconds" "$code" "$log" >>"$summary"
      failed=$((failed + 1))
      ;;
  esac
  rm -f "$skip_file"
done

printf '\n'
cat "$summary"
if [ "$failed" -eq 0 ]; then result=0; else result=1; fi
printf '%s\n' "$result" >"$out/exit-code.txt"
printf '\n[full-check] kroków niezaliczonych: %s; dzienniki i podsumowanie w %s; kod wyjścia %s\n' "$failed" "$out" "$result"
exit "$result"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
