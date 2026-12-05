#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/import-design-tokens.sh
# Responsibility:   Implements import-design-tokens.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Przenosi barwy motywów z @nexus/tokens do nakładki: nagłówek C++ dla miksera ramy okna (ADR-0047).
# Źródło: katalog dist/chromium z pakietu tokenów repozytorium nexus-design (zmienna DANACO_NEXUS_2_TOKENS_DIST).
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tokens="${DANACO_NEXUS_2_TOKENS_DIST:?Ustaw DANACO_NEXUS_2_TOKENS_DIST na katalog dist/chromium z pakietu tokenów nexus-design}"
[[ -f "${tokens}/nexus_theme_tokens.h" ]] || { echo "Brak nexus_theme_tokens.h w ${tokens}" >&2; exit 1; }
cp -- "${tokens}/nexus_theme_tokens.h" "${repo_dir}/src/browser/ui/color/nexus_theme_tokens.h"
echo "Tokeny barw przeniesione do ${repo_dir}/src/browser/ui/color"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
