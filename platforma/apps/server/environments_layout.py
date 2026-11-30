# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Katalogi aplikacji Nexus 2.0 w układzie projektu (rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0” oraz „Wydanie całej aplikacji”,
przebudowa 10.10.2026).

Każda aplikacja (element `nexus-<aplikacja>`) ma `releases/nexus-<aplikacja>/` (wersje, zapisuje potok)
z `rollback/` (punkty cofnięcia produkcji) oraz `environments/{staging,production}/nexus-<aplikacja>/`
z `config/` i `data/`.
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
    ("releases/{application}", PIPELINE_ACCOUNT, PIPELINE_ACCOUNT, 0o755),
    ("environments/staging/{application}", "root", "root", 0o755),
    ("environments/staging/{application}/config", "root", "root", 0o755),
    ("environments/staging/{application}/data", "root", "root", 0o755),
    ("environments/production/{application}", "root", "root", 0o755),
    ("environments/production/{application}/config", "root", "root", 0o755),
    ("environments/production/{application}/data", "root", "root", 0o755),
    ("releases/{application}/rollback", "root", "root", 0o755),
)
PARENT_DIRECTORIES = ("environments/staging", "environments/production", "releases")
DIRECTORIES = tuple(
    Directory(name.format(application=application), owner, group, mode)
    for application in APPLICATIONS
    for name, owner, group, mode in _SUBDIRECTORIES
)


def apply_layout(root: Path = PROJECT_ROOT, chown: Chown = os.chown) -> list[str]:
    """Zakłada katalogi aplikacji i poprawia ich prawa; zwraca zmienione ścieżki.

    Katalogi zbiorcze `environments/<etap>` i `releases` należą do projektu (prawa i ACL katalogu
    projektu), więc powstają tylko, gdy ich brak, i nie są tu poprawiane.
    """
    for parent in PARENT_DIRECTORIES:
        (root / parent).mkdir(parents=True, exist_ok=True)
    return apply_directories(root, chown, DIRECTORIES)
