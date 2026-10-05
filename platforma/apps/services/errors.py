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
