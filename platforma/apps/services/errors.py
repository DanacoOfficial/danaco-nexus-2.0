# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wyjątki rendererów: szablon albo plik wartości, z którego nie powstanie pełny plik."""

from __future__ import annotations


class BladSzablonu(ValueError):
    """Szablon albo plik wartości nie dają poprawnego pliku wynikowego."""


class SwitchError(RuntimeError):
    """Przestawienie albo migracja odrzucone; stan środowiska nie zmienił się w tym kroku."""

    exit_code = 1


class SwitchUsageError(SwitchError):
    """Niepoprawne środowisko, składnik albo argumenty polecenia."""

    exit_code = 2
