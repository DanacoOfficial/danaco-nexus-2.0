#!/usr/bin/env bash
# Przenosi barwy motywów z @nexus/tokens do nakładki: nagłówek C++ dla miksera ramy okna (ADR-0047).
# Źródło: nexus-design-system/packages/tokens/dist/chromium (wynik `pnpm --filter @nexus/tokens build`).
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tokens="${NEXUS_TOKENS_DIST:-${repo_dir}/../nexus-design-system/packages/tokens/dist/chromium}"
[[ -f "${tokens}/nexus_theme_tokens.h" ]] || { echo "Brak nexus_theme_tokens.h w ${tokens}" >&2; exit 1; }
cp -- "${tokens}/nexus_theme_tokens.h" "${repo_dir}/nexus/browser/ui/color/nexus_theme_tokens.h"
echo "Tokeny barw przeniesione do ${repo_dir}/nexus/browser/ui/color"
