"""Wyjątki rendererów: szablon albo plik wartości, z którego nie powstanie pełny plik."""

from __future__ import annotations


class BladSzablonu(ValueError):
    """Szablon albo plik wartości nie dają poprawnego pliku wynikowego."""
