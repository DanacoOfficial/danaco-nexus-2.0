# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/contract/test_declarations.py
# Responsibility:   Implements test_declarations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Deklaracje składnika zgodne z kontraktem aplikacji Free: zdarzenia i punkty rozszerzeń Premium."""

from pathlib import Path

import pytest
from nexus_app_contract.cli import main

SERVICE = Path(__file__).resolve().parents[2]
REPOSITORY = Path(__file__).resolve().parents[4]
SCHEMAS = REPOSITORY / "contracts" / "schemas" / "chat"


def test_event_declaration_matches_registry_and_code(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check-events", "--declaration", str(SCHEMAS / "events.json"), "--source", str(SERVICE / "src")]) == 0
    assert "zgodne" in capsys.readouterr().out


def test_premium_declaration_is_valid(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate-manifest", str(SCHEMAS / "premium-extensions.json")]) == 0
    assert "zgodny" in capsys.readouterr().out

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
