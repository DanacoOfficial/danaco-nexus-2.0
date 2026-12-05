# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/unit/test_readiness.py
# Responsibility:   Implements test_readiness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Raport gotowości: status zbiorczy i odporność kontroli na awarie oraz przekroczenie czasu."""

import asyncio

import pytest

from nexus_chat.service import readiness
from nexus_chat.service.readiness import Check
from support.runtime_factory import answering_runtime, settings, unreachable_runtime


def test_report_is_ok_when_every_check_passes() -> None:
    status, body = readiness.build_report(settings(), [Check("database", True)])
    assert status == 200
    assert body.status == "ok"


def test_report_is_503_when_any_check_fails() -> None:
    checks = [Check("database", True), Check("storage", False, details="unreachable")]
    status, body = readiness.build_report(settings(), checks)
    assert status == 503
    assert [item.ok for item in body.checks] == [True, False]


async def test_checks_pass_for_answering_database() -> None:
    assert await readiness.run_checks(answering_runtime()) == [Check("database", True)]


async def test_failed_dependency_becomes_unreachable_without_error_text() -> None:
    runtime = unreachable_runtime()
    try:
        checks = await readiness.run_checks(runtime)
    finally:
        await runtime.close()
    assert checks == [Check("database", False, details="unreachable")]


async def test_check_exceeding_time_limit_is_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    async def hanging(_: object) -> Check:
        await asyncio.sleep(1)
        return Check("database", True)

    monkeypatch.setattr(readiness, "CHECK_TIMEOUT_SECONDS", 0.01)
    check = await readiness._run_one(answering_runtime(), "database", hanging)
    assert check == Check("database", False, details="unreachable")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
