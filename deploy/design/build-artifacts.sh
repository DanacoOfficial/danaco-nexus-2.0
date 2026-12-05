#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/design/build-artifacts.sh
# Responsibility:   Implements build-artifacts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
#
# Buduje artefakty systemu wyglądu (pakiety @nexus/design-*, dokumentację i galerię).
# Wymaga Node.js 26 i pnpm 12. Uruchomienie z dowolnego katalogu:
#   deploy/design/build-artifacts.sh
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${repo_root}"

pnpm install --frozen-lockfile
pnpm --filter "@nexus/design-*" --if-present run build

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
