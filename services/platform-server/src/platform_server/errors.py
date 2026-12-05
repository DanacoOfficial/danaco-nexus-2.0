# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/errors.py
# Responsibility:   Implements errors.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wyjątki usługi platformy i kody wyjścia poleceń."""

from __future__ import annotations

KOD_BLAD = 1
KOD_ARGUMENTY = 2


class BladInstalacji(RuntimeError):
    """Operacja nie może być dokończona."""

    kod = KOD_BLAD


class BladBlokady(BladInstalacji):
    """Dane wejściowe (rejestr, nazwa, środowisko) są niepoprawne."""

    kod = KOD_ARGUMENTY


class BladSzablonu(ValueError):
    """Rejestr albo plik konfiguracji nie daje poprawnego wyniku."""

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
