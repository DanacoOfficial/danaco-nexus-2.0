# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/schemas.py
# Responsibility:   Implements schemas.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dostęp do schematów z `contracts/schemas/` repozytorium `danaco-nexus-2.0`.

W zbudowanym pakiecie pliki leżą w katalogu `data/` obok kodu; w drzewie źródłowym
czytane są wprost z `contracts/` korzenia repozytorium.
"""

import json
from functools import cache
from pathlib import Path
from typing import Any

_PACKAGE_DIR = Path(__file__).resolve().parent
_REPOSITORY_CONTRACTS = _PACKAGE_DIR.parents[3] / "contracts" / "schemas"


def contracts_dir() -> Path:
    bundled = _PACKAGE_DIR / "data"
    return bundled if bundled.is_dir() else _REPOSITORY_CONTRACTS


@cache
def load_schema(relative_path: str) -> Any:
    return json.loads((contracts_dir() / relative_path).read_text(encoding="utf-8"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
