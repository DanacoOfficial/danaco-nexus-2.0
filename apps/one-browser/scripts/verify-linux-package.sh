#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/verify-linux-package.sh
# Responsibility:   Implements verify-linux-package.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
# Nexus One — test pakietu deb w czystym kontenerze Debiana (ADR-0039): instalacja przez apt z zależnościami,
# polecenie w /usr/bin, wersja z marką Nexus One, plik .desktop i katalog instalacji.
#
# Użycie: scripts/verify-linux-package.sh <pakiet .deb> [obraz, domyślnie docker.io/library/debian:trixie]
set -euo pipefail

package=${1:?Użycie: verify-linux-package.sh <pakiet .deb> [obraz]}
image=${2:-docker.io/library/debian:trixie}
package=$(realpath "${package}")

podman run --rm -v "${package}:/tmp/nexus-one.deb:ro,Z" "${image}" bash -euo pipefail -c '
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq /tmp/nexus-one.deb > /dev/null
  version=$(nexus-one-stable --version)
  echo "wersja: ${version}"
  [[ "${version}" == "Nexus One "* ]]
  desktop=/usr/share/applications/nexus-one.desktop
  grep -q "^Name=Nexus One$" "${desktop}"
  grep -q "^Exec=/usr/bin/nexus-one-stable" "${desktop}"
  test -x /opt/danaco/nexus-one/chrome
  dpkg -s nexus-one-stable | grep -E "^(Package|Version|Maintainer):"
  echo "PAKIET POPRAWNY"
'

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
