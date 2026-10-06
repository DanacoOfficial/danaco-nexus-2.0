#!/usr/bin/env bash
# Uruchamia orkiestrator budowy Nexus 2.0 (build/tools/orkiestrator.py), gdy żaden przebieg nie pracuje; orkiestrator sam czeka na odnowienie limitu konta.
set -euo pipefail
B=/danaco-projects/nexus-home/build
CLAUDE=/danaco/uzytkownik/claude-code/bin/claude
LOG=/danaco-services/logs/nexus-home/build/resume.log
CISZA_MIN=30
mkdir -p "$(dirname "$LOG")"
exec 9>"$B/state/.resume.lock"
flock -n 9 || exit 0
log() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" >> "$LOG"; }

pozostale=$(python3 -c "import json,glob; print(sum(json.load(open(p))['stan']!='zakonczony' for p in glob.glob('$B/state/*.json')))")
[ "$pozostale" -eq 0 ] && { log "budowa ukończona, brak pracy"; exit 0; }

aktywne=$(find "$B/state" "$B/logs" -mmin -$CISZA_MIN -type f ! -name '.resume.lock' ! -name orchestration-state.json ! -name orkiestrator.log ! -name koszty.md 2>/dev/null | head -1 || true)
[ -z "$aktywne" ] && aktywne=$(find /danaco/uzytkownik/admin/.claude/projects -path '*/subagents/workflows/*' -name 'agent-*.jsonl' -mmin -$CISZA_MIN 2>/dev/null | head -1 || true)
[ -n "$aktywne" ] && { log "przebieg aktywny ($aktywne), pomijam"; exit 0; }

log "brak aktywności od $CISZA_MIN min, wznawiam (pozostało kroków: $pozostale)"
cd /danaco-projects/nexus-home
if python3 "$B/tools/orkiestrator.py" >> "$LOG" 2>&1; then
  log "orkiestrator zakończył przebieg: $(tail -1 "$B/logs/orkiestrator.log")"
else
  log "orkiestrator zakończony błędem (kod $?)"
fi
