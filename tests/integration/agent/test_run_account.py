# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_run_account.py
# Responsibility:   Implements test_run_account.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Konto przebiegu w procesie narzędzi: brak `DANACO_NEXUS_2_OWNER_ID` jest odmową, nie kontem
administratora."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from nexus_agent.run_account import ACCOUNT_VARIABLE, MissingRunAccount, run_account


@pytest.mark.parametrize("value", ["", "   ", "nie-uuid"])
def test_missing_or_invalid_account_is_refused(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(ACCOUNT_VARIABLE, value)
    with pytest.raises(MissingRunAccount):
        run_account()


def test_absent_variable_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ACCOUNT_VARIABLE, raising=False)
    with pytest.raises(MissingRunAccount):
        run_account()


def test_valid_account_is_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    account = uuid.uuid4()
    monkeypatch.setenv(ACCOUNT_VARIABLE, f" {account} ")
    assert run_account() == account


def test_tool_server_does_not_start_without_account(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from nexus_agent.tools import server

    monkeypatch.setenv("DANACO_NEXUS_2_RUN_ID", str(uuid.uuid4()))
    monkeypatch.delenv(ACCOUNT_VARIABLE, raising=False)
    monkeypatch.setenv("DANACO_NEXUS_2_WORK_DIR", str(tmp_path / "work"))
    server.get_settings.cache_clear()
    try:
        with pytest.raises(MissingRunAccount):
            server.ToolServer()
    finally:
        server.get_settings.cache_clear()


def test_browser_without_explicit_account_needs_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    from nexus_agent.creative.browser import Browser

    monkeypatch.delenv(ACCOUNT_VARIABLE, raising=False)
    with pytest.raises(MissingRunAccount):
        _ = Browser().owner


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
