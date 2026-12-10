# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/extensions.py
# Responsibility:   Loads the Premium extension point declaration of Nexus Cloud.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Deklaracja punktów rozszerzeń Premium aplikacji Cloud (``premium-extensions.json``).

W zbudowanym pakiecie plik leży w katalogu ``data/`` obok kodu; w drzewie źródłowym jest czytany
z ``contracts/schemas/cloud/`` korzenia repozytorium.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Final

_PACKAGE_DIR = Path(__file__).resolve().parent
_BUNDLED: Final = _PACKAGE_DIR / "data" / "premium-extensions.json"
_REPOSITORY: Final = (
    _PACKAGE_DIR.parents[3] / "contracts" / "schemas" / "cloud" / "premium-extensions.json"
)


@dataclass(frozen=True)
class ExtensionPoint:
    """Klasa opisuje punkt rozszerzenia: identyfikator i zachowanie w planie Free."""

    extension_id: str
    free_behavior: str


def declaration_path() -> Path:
    return _BUNDLED if _BUNDLED.is_file() else _REPOSITORY


@cache
def extension_points() -> dict[str, ExtensionPoint]:
    """Funkcja zwraca punkty rozszerzeń z deklaracji według identyfikatora."""
    document = json.loads(declaration_path().read_text(encoding="utf-8"))
    return {
        item["id"]: ExtensionPoint(item["id"], item["free_behavior"])
        for item in document["extensions"]
    }


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
