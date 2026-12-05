# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/test_engine.py
# Responsibility:   Implements test_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from home_api.config import Settings
from home_api.db.engine import create_engine


def test_create_engine_without_url_returns_none() -> None:
    assert create_engine(Settings()) is None


def test_create_engine_with_url_returns_engine() -> None:
    engine = create_engine(Settings(database_url="sqlite+aiosqlite:///:memory:"))
    assert engine is not None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
