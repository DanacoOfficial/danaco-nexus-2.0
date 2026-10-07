"""Katalogi aplikacji Nexus 2.0 w układzie Nexus 1.0 (rozstrzygnięcia 28 i 29).

Każda aplikacja (element `nexus-<aplikacja>`) ma `wersje/` (zapisuje potok), `przedsionek/` i
`produkcja/` z `konfiguracja/` i `dane/` oraz `przywracanie/` (punkty cofnięcia produkcji).
"""

from __future__ import annotations

import os
from pathlib import Path

from .pipeline.registry_layout import (
    PIPELINE_ACCOUNT,
    PROJECT_ROOT,
    Chown,
    Directory,
    apply_directories,
    releasable_applications,
)

#: katalogi elementów wszystkich 16 aplikacji (wydawalne wpisy rejestru `repositories.toml`)
APPLICATIONS = tuple(f"nexus-{application}" for application in releasable_applications())
_SUBDIRECTORIES = (
    ("wersje", PIPELINE_ACCOUNT, PIPELINE_ACCOUNT, 0o755),
    ("przedsionek", "root", "root", 0o755),
    ("przedsionek/konfiguracja", "root", "root", 0o755),
    ("przedsionek/dane", "root", "root", 0o755),
    ("produkcja", "root", "root", 0o755),
    ("produkcja/konfiguracja", "root", "root", 0o755),
    ("produkcja/dane", "root", "root", 0o755),
    ("przywracanie", "root", "root", 0o755),
)
DIRECTORIES = tuple(
    Directory(f"{application}/{name}", owner, group, mode)
    for application in APPLICATIONS
    for name, owner, group, mode in _SUBDIRECTORIES
)


def apply_layout(root: Path = PROJECT_ROOT, chown: Chown = os.chown) -> list[str]:
    """Zakłada katalogi aplikacji i poprawia ich prawa; zwraca zmienione ścieżki."""
    return apply_directories(root, chown, DIRECTORIES)
