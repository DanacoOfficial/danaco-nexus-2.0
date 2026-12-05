# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/contract/test_internal_surface.py
# Responsibility:   Implements test_internal_surface.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Powierzchnia wewnętrzna usługi: brak tras `healthz`/`readyz` w kodzie źródłowym."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src"
OBSOLETE_HEALTH_ROUTES = re.compile(r"healthz|readyz")


def test_source_has_no_obsolete_health_routes() -> None:
    offenders = [
        str(path.relative_to(ROOT))
        for path in SOURCE.rglob("*.py")
        if OBSOLETE_HEALTH_ROUTES.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
