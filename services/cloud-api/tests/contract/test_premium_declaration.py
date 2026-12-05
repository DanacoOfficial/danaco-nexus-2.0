# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/contract/test_premium_declaration.py
# Responsibility:   Implements test_premium_declaration.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from pathlib import Path
from typing import Any

DECLARATION = Path(__file__).resolve().parents[4] / "contracts" / "schemas" / "cloud" / "premium-extensions.json"


def _declaration() -> dict[str, Any]:
    declaration: dict[str, Any] = json.loads(DECLARATION.read_text(encoding="utf-8"))
    return declaration


def test_declaration_belongs_to_cloud() -> None:
    declaration = _declaration()
    assert declaration["app"] == "cloud"
    assert declaration["schema_version"] == 1


def test_every_extension_is_cloud_scoped_and_unique() -> None:
    extensions = _declaration()["extensions"]
    assert isinstance(extensions, list) and extensions
    identifiers = [item["id"] for item in extensions]
    assert len(set(identifiers)) == len(identifiers)
    for item in extensions:
        assert item["id"].startswith("cloud.")
        assert item["app"] == "cloud"
        assert item["funnel"] == {
            "viewed": "cloud.premium_extension.viewed",
            "activated": "cloud.premium_extension.activated",
        }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
