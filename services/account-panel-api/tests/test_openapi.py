# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import json
from pathlib import Path

from home_api.config import Settings
from home_api.main import create_app

OPENAPI_PATH = Path(__file__).resolve().parents[3] / "contracts" / "schemas" / "account-panel" / "openapi.json"


def test_committed_openapi_matches_application() -> None:
    committed = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
    assert committed == create_app(Settings()).openapi()
