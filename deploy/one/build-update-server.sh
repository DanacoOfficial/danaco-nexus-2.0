#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/one/build-update-server.sh
# Responsibility:   Implements build-update-server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
#
# Buduje statyczny plik wykonywalny serwera aktualizacji Omaha (services/one-update-server).
# Użycie: deploy/one/build-update-server.sh <katalog wyjściowy>
# Wynik: <katalog wyjściowy>/update-server (CGO wyłączone, ścieżki źródeł usunięte z pliku).
set -euo pipefail

output="${1:?Podaj katalog wyjściowy}"
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

mkdir -p "${output}"
(cd "${repo}/services/one-update-server" && CGO_ENABLED=0 go build -trimpath -o "${output}/update-server" ./cmd/update-server)
echo "Zbudowano ${output}/update-server"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
